import json

import flet as ft

from .entity_editor import EntityEditor
from .entity_panel import EntityListPanel
from .system_panel import SystemConfigPanel


class CSSGui:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Starsector 星系配置生成器"
        self._configure_window()

        self.entities = []
        self.system_panel = SystemConfigPanel()
        self.entity_panel = EntityListPanel(
            add_callback=lambda _event: self.add_entity(),
            edit_callback=lambda _event: self.edit_entity(),
            delete_callback=lambda _event: self.delete_entity(),
        )
        self.file_picker = ft.FilePicker()
        self.page.services.append(self.file_picker)

        self.page.add(
            ft.Column(
                controls=[
                    ft.Container(
                        expand=True,
                        content=ft.ListView(
                            controls=[
                                self.system_panel.root,
                                self.entity_panel.root,
                            ],
                            spacing=12,
                            padding=12,
                        ),
                    ),
                    ft.Container(
                        padding=ft.padding.only(left=12, right=12, bottom=12),
                        content=ft.Row(
                            controls=[ft.ElevatedButton("导出 JSON", on_click=self.export_json)],
                            alignment=ft.MainAxisAlignment.END,
                        ),
                    ),
                ],
                expand=True,
            )
        )
        self.page.update()

    def _configure_window(self):
        self.page.window.width = 980
        self.page.window.height = 720
        self.page.window.min_width = 720
        self.page.window.min_height = 520

    def add_entity(self):
        self.open_entity_editor()

    def edit_entity(self):
        index = self.entity_panel.get_selected_index()
        if index is None:
            self.show_message("请先选择一个实体")
            return
        self.open_entity_editor(self.entities[index], index)

    def delete_entity(self):
        index = self.entity_panel.get_selected_index()
        if index is None:
            self.show_message("请先选择一个实体")
            return
        del self.entities[index]
        self.refresh_entity_list()

    def refresh_entity_list(self):
        self.entity_panel.refresh(self.entities)

    def open_entity_editor(self, entity=None, index=None):
        def save_entity(data):
            if index is not None:
                self.entities[index] = data
            else:
                self.entities.append(data)
            self.refresh_entity_list()

        EntityEditor(
            self.page,
            entity=entity,
            entity_index=index,
            entities=self.entities,
            save_callback=save_entity,
        )

    async def export_json(self, _event=None):
        try:
            system_id = self.system_panel.get_system_id()
            system_data = self.system_panel.to_data()
        except (json.JSONDecodeError, ValueError) as exc:
            self.show_error_dialog(f"输入错误：{exc}")
            return

        system_data["entities"] = self.entities
        export_data = {system_id: system_data}
        path = await self.file_picker.save_file(
            file_name="customStarSystems.json",
            allowed_extensions=["json"],
        )
        print(export_data)
        if not path:
            return
        with open(path, "w", encoding="utf-8") as file:
            json.dump(export_data, file, indent=4, ensure_ascii=False)
        self.show_message("导出成功")

    def show_message(self, message):
        dialog = ft.AlertDialog(
            title=ft.Text("提示"),
            content=ft.Text(message),
            actions=[
                ft.TextButton("确定", on_click=lambda _event: self.close_dialog(dialog)),
            ],
        )
        self.page.show_dialog(dialog)

    def show_error_dialog(self, message):
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("无法导出 JSON"),
            content=ft.Text(message),
            actions=[
                ft.TextButton("确定", on_click=lambda _event: self.close_dialog(dialog)),
            ],
        )
        self.page.show_dialog(dialog)

    def close_dialog(self, dialog):
        dialog.open = False
        dialog.update()
