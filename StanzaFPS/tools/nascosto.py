"""Avvia un programma (Godot) su un DESKTOP INVISIBILE di Windows: niente finestra, niente icona nella barra, niente
focus rubato e niente audio. Serve per screenshot e FPS mentre l'utente lavora al PC. Il gioco disegna davvero
(scheda video compresa), ma su un desktop a parte che non si vede mai.
Se il desktop invisibile non si può creare NON avvia niente (mai la finestra sul desktop vero).

Uso:  python tools/nascosto.py [--tempo=SECONDI] programma.exe argomenti...
Stampa quello che stampa il programma ed esce col suo codice (124 = tempo scaduto: chiude tutto, figli compresi).
"""
import ctypes
import msvcrt
import os
import subprocess
import sys
import tempfile
from ctypes import wintypes as w

k = ctypes.WinDLL("kernel32", use_last_error=True)
u = ctypes.WinDLL("user32", use_last_error=True)


class STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR), ("lpTitle", w.LPWSTR),
                ("dwX", w.DWORD), ("dwY", w.DWORD), ("dwXSize", w.DWORD), ("dwYSize", w.DWORD),
                ("dwXCountChars", w.DWORD), ("dwYCountChars", w.DWORD), ("dwFillAttribute", w.DWORD),
                ("dwFlags", w.DWORD), ("wShowWindow", w.WORD), ("cbReserved2", w.WORD), ("lpReserved2", ctypes.c_void_p),
                ("hStdInput", w.HANDLE), ("hStdOutput", w.HANDLE), ("hStdError", w.HANDLE)]


class PROCINFO(ctypes.Structure):
    _fields_ = [("hProcess", w.HANDLE), ("hThread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


u.CreateDesktopW.restype = w.HANDLE
u.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]
u.CloseDesktop.argtypes = [w.HANDLE]
k.CreateJobObjectW.restype = w.HANDLE
k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
k.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
k.ResumeThread.argtypes = [w.HANDLE]
k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
k.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
k.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL, w.DWORD, ctypes.c_void_p,
                             w.LPCWSTR, ctypes.POINTER(STARTUPINFO), ctypes.POINTER(PROCINFO)]


def avvia(cmd, tempo=120.0):
    """Ritorna (codice, testo stampato)."""
    if "godot" in os.path.basename(cmd[0]).lower():
        cmd = [cmd[0], "--audio-driver", "Dummy"] + cmd[1:]
    nome = "mauro_nascosto_%d" % os.getpid()
    desk = u.CreateDesktopW(nome, None, None, 0, 0x10000000, None)
    if not desk:
        raise SystemExit("desktop invisibile non creato (errore %d): non avvio niente" % ctypes.get_last_error())
    job = k.CreateJobObjectW(None, None)
    info = (ctypes.c_byte * 144)()                                  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (64 bit)
    ctypes.cast(ctypes.byref(info, 16), ctypes.POINTER(w.DWORD))[0] = 0x2000   # se chi avvia muore, muore anche il gioco
    ok_job = job and k.SetInformationJobObject(job, 9, info, 144)
    with tempfile.TemporaryFile() as out:
        h = msvcrt.get_osfhandle(out.fileno())
        os.set_handle_inheritable(h, True)
        si = STARTUPINFO(cb=ctypes.sizeof(STARTUPINFO), lpDesktop=nome, dwFlags=0x100, hStdOutput=h, hStdError=h)
        pi = PROCINFO()
        # sospeso + senza console + priorità sotto il normale (non rallenta chi lavora)
        if not k.CreateProcessW(None, ctypes.create_unicode_buffer(subprocess.list2cmdline(cmd)), None, None, True,
                                0x4 | 0x08000000 | 0x4000, None, None, ctypes.byref(si), ctypes.byref(pi)):
            u.CloseDesktop(desk)
            raise SystemExit("programma non avviato (errore %d)" % ctypes.get_last_error())
        if not ok_job or not k.AssignProcessToJobObject(job, pi.hProcess):
            k.TerminateProcess(pi.hProcess, 1)
            raise SystemExit("gruppo di processi non creato: non avvio niente")
        k.ResumeThread(pi.hThread)
        fine = k.WaitForSingleObject(pi.hProcess, int(tempo * 1000))
        code = w.DWORD(124)
        if fine == 0:
            k.GetExitCodeProcess(pi.hProcess, ctypes.byref(code))
        k.TerminateJobObject(job, 124)
        k.WaitForSingleObject(pi.hProcess, 5000)
        u.CloseDesktop(desk)
        out.seek(0)
        return code.value, out.read().decode("utf8", "replace")


if __name__ == "__main__":
    a = sys.argv[1:]
    t = 120.0
    if a and a[0].startswith("--tempo="):
        t = float(a.pop(0)[8:])
    if not a:
        raise SystemExit(__doc__)
    codice, testo = avvia(a, t)
    sys.stdout.buffer.write(testo.encode("utf8"))
    sys.exit(codice)
