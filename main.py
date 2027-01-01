"""Entry-point shim: `python main.py` delegates to app.main.main()."""
from app.main import main

if __name__ == '__main__':
    main()
