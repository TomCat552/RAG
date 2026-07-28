from app.worker import run_worker

if __name__ == "__main__":
    try:
        run_worker()
    except KeyboardInterrupt:
        print("\nWorker stopped")
    except Exception as e:
        print(f"Worker crashed: {e}")
