import flet as ft
from flet import Colors as COLORS

from .schemas import ENTITY_TYPES

class EntityListPanel:
    def __init__(self, add_callback, edit_callback, delete_callback):
        self.entities = []
        self.selected_index = None
        self.list_view = ft.ListView(height=180, spacing=2)
        self.root = ft.Container(
            padding=12,
            border=ft.border.all(1, COLORS.OUTLINE_VARIANT),
            border_radius=8,
            content=ft.Column(
                controls=[
                    ft.Text("实体配置", size=18, weight=ft.FontWeight.BOLD),
                    ft.Container(
                        content=self.list_view,
                        border=ft.border.all(1, COLORS.OUTLINE_VARIANT),
                        border_radius=6,
                        padding=4,
                    ),
                    ft.Row(
                        [
                            ft.ElevatedButton("添加", on_click=add_callback),
                            ft.ElevatedButton("编辑", on_click=edit_callback),
                            ft.ElevatedButton("删除", on_click=delete_callback),
                        ],
                        spacing=8,
                    ),
                ],
                spacing=8,
            ),
        )

    def refresh(self, entities):
        self.entities = entities
        if self.selected_index is not None and self.selected_index >= len(entities):
            self.selected_index = None
        self.list_view.controls = [
            ft.ListTile(
                title=ft.Text(self._entity_title(entity)),
                selected=self.selected_index == index,
                on_click=lambda _event, i=index: self.select(i),
            )
            for index, entity in enumerate(entities)
        ]
        self.list_view.update()

    def select(self, index):
        self.selected_index = index
        self.refresh(self.entities)

    def get_selected_index(self):
        return self.selected_index

    def _entity_title(self, entity):
        entity_type = entity.get("entity", "")
        label = dict(ENTITY_TYPES).get(entity_type, entity_type)
        name = entity.get("name", "")
        suffix = f" - {name}" if name else ""
        return f"{label} ({entity_type}){suffix}"
