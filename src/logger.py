# src/logger.py
import datetime

class Logger:
    def __init__(self, logfile="log.txt"):
        self.logfile = logfile

    def log(self, message):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self.logfile, "a") as f:
            f.write(f"[{timestamp}] {message}\n")
