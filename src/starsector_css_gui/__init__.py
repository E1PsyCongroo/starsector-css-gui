import flet as ft

from .app import CSSGui


def main():
    ft.app(target=lambda page: CSSGui(page))


if __name__ == "__main__":
    main()
