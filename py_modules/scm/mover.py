"""0.3.24 «Менеджер игр» (решение пользователя 08.12.2026): перенос и удаление файлов игры — ТОЛЬКО по команде
пользователя в окне «Менеджер игр» (вызывается только из api.Backend.manager_*). Закон: CORE_LOGIC §7.

Перенос: копия во временную папку плагина КУДА/.cartridge/moving/<id>/ (sha256 при чтении исходника, fsync,
сброс кэша, перечитывание копии с накопителя и сверка) → переименование на место внутри того же накопителя →
только потом удаление исходника (ровно посчитанные файлы; чужие новые файлы и непустые папки остаются).
Любой сбой до установки — исходник цел, временная папка убирается. Внутренний диск не трогается никогда.
"""
import errno
import hashlib
import os
import shutil

from . import manifest as mf

MOVING = mf.DIR + "/moving"
CHUNK = 4 * 1024 * 1024
RESERVE = 64 * 1024 * 1024                       # запас свободного места сверх размера игры


class MoveError(Exception):
    """Код причины для окна: space, exists, cancelled, verify, gone, link, busy…"""


def free_bytes(mount):
    st = os.statvfs(mount)
    return st.f_bavail * st.f_frsize


def taken(mount, rel):
    """Путь rel уже есть на накопителе — без учёта регистра (exFAT/FAT регистр не различают)."""
    p = mount
    for part in rel.split("/"):
        try:
            names = os.listdir(p)
        except OSError:
            return False
        hit = next((n for n in names if n.lower() == part.lower()), None)
        if hit is None:
            return False
        p = os.path.join(p, hit)
    return True


def check(dst_mount, u):
    """До старта: место и свободные пути. → None или MoveError."""
    for t in u["tops"]:
        if taken(dst_mount, t):
            raise MoveError("exists")
    if free_bytes(dst_mount) < u["size"] + max(RESERVE, u["size"] // 50):
        raise MoveError("space")


def stage_dir(dst_mount, job_id):
    base = os.path.join(dst_mount, MOVING)
    for d in (os.path.join(dst_mount, mf.DIR), base):
        if os.path.islink(d):
            raise MoveError("link")
    os.makedirs(base, exist_ok=True)
    st = os.path.join(base, job_id)
    if not mf._inside(dst_mount, st):
        raise MoveError("link")
    os.makedirs(st)
    return st


def _hash_file(path, drop=True):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        if drop:
            try:
                os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)    # читать с накопителя, не из кэша
            except (AttributeError, OSError):
                pass
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def copy_verify(src_mount, stage, u, cancelled, progress):
    """Копия каждого файла в stage/<путь> + сверка sha256 с перечитанной копией."""
    done = 0
    for rel in u["files"]:
        src, dst = os.path.join(src_mount, rel), os.path.join(stage, rel)
        if os.path.islink(src):
            raise MoveError("link")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        h = hashlib.sha256()
        try:
            with open(src, "rb") as fi, open(dst, "xb") as fo:
                while True:
                    if cancelled():
                        raise MoveError("cancelled")
                    b = fi.read(CHUNK)
                    if not b:
                        break
                    h.update(b)
                    fo.write(b)
                    done += len(b)
                    progress(done)
                fo.flush()
                os.fsync(fo.fileno())
                try:
                    os.posix_fadvise(fo.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
                except (AttributeError, OSError):
                    pass
        except FileNotFoundError:
            raise MoveError("gone")
        if _hash_file(dst) != h.hexdigest():
            raise MoveError("verify")
        shutil.copystat(src, dst, follow_symlinks=False)


def _fsync_dir(path):
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def install(dst_mount, stage, u):
    """Переименование stage/<top> → КУДА/<top> (тот же накопитель). Путь занят → MoveError, ничего не перезаписываем."""
    for t in u["tops"]:
        if taken(dst_mount, t):
            raise MoveError("exists")
    for t in u["tops"]:
        dst = os.path.join(dst_mount, t)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.lexists(dst):
            raise MoveError("exists")
        os.rename(os.path.join(stage, t), dst)
        _fsync_dir(os.path.dirname(dst))


def cleanup_stage(dst_mount, stage):
    """Убрать ТОЛЬКО свою временную папку КУДА/.cartridge/moving/<id>."""
    base = os.path.realpath(os.path.join(dst_mount, MOVING))
    real = os.path.realpath(stage)
    if os.path.dirname(real) != base or os.path.islink(stage):
        return False
    shutil.rmtree(real, ignore_errors=True)
    return True


def cleanup_all(mount):
    """0.3.24 (ответ 7): при открытии «Менеджера» — остатки прерванных переносов в .cartridge/moving/ этого накопителя."""
    base = os.path.join(mount, MOVING)
    if os.path.islink(os.path.join(mount, mf.DIR)) or os.path.islink(base) or not os.path.isdir(base):
        return 0
    n = 0
    for name in os.listdir(base):
        if cleanup_stage(mount, os.path.join(base, name)):
            n += 1
    return n


def remove_files(mount, files, dirs):
    """Удалить ровно эти файлы, затем — только опустевшие папки из dirs (снизу вверх). Чужие файлы остаются."""
    for rel in files:
        p = os.path.join(mount, rel)
        if not mf.safe_rel(rel) or not mf._inside(mount, p) or os.path.islink(p):
            continue
        try:
            os.remove(p)
        except FileNotFoundError:
            pass
    for top in dirs:
        root = os.path.join(mount, top)
        if os.path.islink(root) or not os.path.isdir(root):
            continue
        for d, _, _ in sorted(os.walk(root), key=lambda x: -len(x[0])):
            try:
                os.rmdir(d)
            except OSError as e:
                if e.errno not in (errno.ENOTEMPTY, errno.EEXIST, errno.ENOENT):
                    raise
    for rel in files:                                        # пустые папки игры (подпапка с одним файлом и т.п.)
        _fsync_dir(os.path.dirname(os.path.join(mount, rel)))


def open_by_process(paths):
    """Файлы игры открыты каким-либо процессом (игра запущена)? Один проход по /proc, только чтение."""
    prefixes = tuple(os.path.realpath(p) for p in paths)
    if not prefixes:
        return False
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except OSError:
        return False
    for pid in pids:
        base = "/proc/" + pid
        try:
            fds = ["fd/" + fd for fd in os.listdir(base + "/fd")]
        except OSError:
            continue                                     # чужой процесс или уже завершился
        links = []
        for name in ["cwd"] + fds:
            try:
                links.append(os.readlink(base + "/" + name))
            except OSError:
                pass                                     # дескриптор закрылся, пока смотрели
        for ln in links:
            if any(ln == p or ln.startswith(p + "/") for p in prefixes):
                return True
    return False
