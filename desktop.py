"""Private, offline Windows desktop launcher using Edge's app window."""
import logging, os, secrets, subprocess, sys, threading, time
from pathlib import Path
from contextlib import contextmanager

def data_directory():
    return Path(os.environ["LOCALAPPDATA"])/"FlowerLedger"

@contextmanager
def single_instance(root):
    import msvcrt
    root.mkdir(parents=True,exist_ok=True)
    with (root/"instance.lock").open("a+b") as lock:
        lock.seek(0,2)
        if lock.tell()==0: lock.write(b"0"); lock.flush()
        lock.seek(0)
        try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError: raise RuntimeError("Flower Ledger is already running. Close its existing window first.")
        try: yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)

def edge_path():
    for key in ("ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA"):
        base=os.environ.get(key)
        if base:
            p=Path(base)/"Microsoft"/"Edge"/"Application"/"msedge.exe"
            if p.is_file(): return p
    raise RuntimeError("Microsoft Edge is required for the desktop window. Install or repair Edge, then try again.")

def show_error(message):
    import ctypes
    ctypes.windll.user32.MessageBoxW(None,str(message),"Flower Ledger",0x10)

def run():
    if os.name!="nt": raise RuntimeError("This launcher is designed for Windows 10/11.")
    root=data_directory()
    with single_instance(root):
        logging.basicConfig(filename=root/"launcher.log",level=logging.INFO,
                            format="%(asctime)s %(levelname)s %(message)s")
        edge=edge_path()
        os.environ["FLOWER_DESKTOP"]="1"
        os.environ["TRACKER_DATA"]=str(root/"data")
        os.environ["SCAN_KEY"]=secrets.token_urlsafe(48)
        import app as ledger
        from waitress import create_server
        stop=threading.Event()
        launch_token=secrets.token_urlsafe(32)
        ledger.app.config.update(DESKTOP_TOKEN=launch_token,DESKTOP_EXIT=stop,
            SESSION_COOKIE_NAME="flower_"+secrets.token_hex(8))
        # Never bind to the LAN, and never run a publicly accessible server.
        server=create_server(ledger.app,host="127.0.0.1",port=0,threads=4)
        host=f"127.0.0.1:{server.effective_port}"
        ledger.app.config["DESKTOP_HOST"]=host
        def maintain_loop():
            while not stop.is_set():
                try: ledger.maintain()
                except Exception: logging.exception("Backup maintenance failed")
                stop.wait(60)
        worker=threading.Thread(target=maintain_loop,daemon=True)
        service=threading.Thread(target=server.run,daemon=True)
        worker.start(); service.start()
        process=None
        try:
            url=f"http://{host}/desktop/start/{launch_token}"
            # Private dedicated browser profile; no account or sync required.
            process=subprocess.Popen([str(edge),f"--user-data-dir={root/'window-profile'}",
                "--no-first-run","--no-default-browser-check","--disable-sync",
                "--disable-background-mode","--disable-background-networking","--disable-features=msEdgeSidebarV2",
                f"--app={url}"])
            while not stop.wait(.5):
                if process.poll() is not None: break
        finally:
            stop.set()
            # Finish ledger writes before ending the server/instance lock.
            worker.join()
            server.close()
            server.task_dispatcher.shutdown(cancel_pending=True,timeout=60)
            with ledger.maintenance_lock(): pass
            if process and process.poll() is None:
                # The dedicated Edge process belongs exclusively to this app.
                process.terminate()
                try: process.wait(timeout=5)
                except subprocess.TimeoutExpired: process.kill()

def main():
    try: run()
    except Exception as exc:
        logging.exception("Flower Ledger startup failed")
        if os.name=="nt": show_error(exc)
        else: raise

if __name__=="__main__": main()
