import tkinter as tk
from rate_limiter.app import RateLimiterApp


def main():
    root = tk.Tk()
    RateLimiterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
