import threading

shared_val = 0
lock = threading.Lock()

def task0():
	lock.acquire()
	global shared_val
	shared_val += 1
	print("task0: ", shared_val)
	lock.release()
	
def task1():
	lock.acquire()
	global shared_val
	shared_val += 1
	print("task1: ", shared_val)
	lock.release()

if __name__ == "__main__":
	threading.Thread(target=task0).start()
	threading.Thread(target=task1).start()
