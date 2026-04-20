import flet as ft
from flet import Colors as COLORS

from .field_control import FieldControl, FieldControlLayout
from .schemas import SUPPORTED_SYSTEM_FIELDS, SYSTEM_FIELD_SPECS


class Layout:
    PANEL_PADDING = FieldControlLayout.UNIT * 3
    PANEL_RADIUS = FieldControlLayout.UNIT * 2
    TITLE_SIZE = 18
    GAP = FieldControlLayout.GAP


class SystemConfigPanel:
    def __init__(self):
        self.system_id = ft.TextField(
            label="星系配置 ID",
            value="custom_system",
            tooltip="导出时使用的顶层星系配置 ID, 必须唯一",
            expand=True,
        )
        self.controls = {}
        self.root = ft.Container(
            padding=Layout.PANEL_PADDING,
            border=ft.border.all(FieldControlLayout.BORDER_WIDTH, COLORS.OUTLINE_VARIANT),
            border_radius=Layout.PANEL_RADIUS,
            content=ft.Column(
                controls=[
                    ft.Text("星系配置", size=Layout.TITLE_SIZE, weight=ft.FontWeight.BOLD),
                    self.system_id,
                    *self._build_fields(),
                ],
                spacing=Layout.GAP,
            ),
        )

    def _build_fields(self):
        views = []
        for field in SUPPORTED_SYSTEM_FIELDS:
            control = FieldControl(SYSTEM_FIELD_SPECS[field])
            self.controls[field] = control
            views.append(control.view)
        return views

    def get_system_id(self):
        system_id = self.system_id.value.strip()
        if not system_id:
            raise ValueError("星系配置 ID 不能为空")
        return system_id

    def to_data(self):
        system_data = {}
        for field, control in self.controls.items():
            value = control.parse()
            if value is not None:
                system_data[field] = value
        return system_data
