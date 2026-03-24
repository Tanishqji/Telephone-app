from PyQt5.QtCore import QThread, pyqtSignal


from config.setting import *

## this i the class for background work that does not interupt the main ui .

class BackgroundWorker(QThread):
    task_completed = pyqtSignal(object)
    
    def __init__(self, task_func, *args, **kwargs):
        super().__init__()
        self.task_func = task_func
        self.args = args
        self.kwargs = kwargs
        self._is_running = True
## this uses a try except fun for running the task and if there is an error it will print it to the console but it will not crash the main ui   
    def run(self):
        if self._is_running:
            try:
                result = self.task_func(*self.args, **self.kwargs)
                self.task_completed.emit(result)
            except Exception as e:
                print(f"Background task error: {e}")
## checks that work is done or not then  stops it    
    def stop(self):
        self._is_running = False
        self.quit()
        self.wait(1000)