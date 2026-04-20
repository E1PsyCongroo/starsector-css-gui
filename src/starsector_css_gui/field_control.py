from dataclasses import replace
from typing import Union
import flet as ft
from flet import Colors as COLORS

from .schemas import FieldKind, FieldSpec


class FieldControlLayout:
    UNIT = 4
    BORDER_WIDTH = 1
    GRID_COLUMNS = 12
    MIN_PAGE_COUNT = 1
    GAP = UNIT * 2
    GAP_DENSE = UNIT
    GROUP_PADDING = UNIT * 3
    GROUP_RADIUS = UNIT * 2
    MULTI_CHOICE_PAGE_SIZE = UNIT * 2
    LONGTEXT_MIN_LINES = UNIT - 1
    LONGTEXT_MAX_LINES = UNIT * 2
    HALF_WIDTH = GRID_COLUMNS // 2
    QUARTER_WIDTH = GRID_COLUMNS // 4
    THIRD_WIDTH = GRID_COLUMNS // 3
    ACTION_BUTTON_COUNT = 3
    QUARTER_COL = {"xs": HALF_WIDTH, "sm": QUARTER_WIDTH}
    THIRD_COL = {"xs": GRID_COLUMNS, "sm": THIRD_WIDTH}
    ACTION_INPUT_COL = {"xs": GRID_COLUMNS, "md": HALF_WIDTH}
    ACTION_BUTTON_COL = {
        "xs": HALF_WIDTH,
        "md": (GRID_COLUMNS - HALF_WIDTH) // ACTION_BUTTON_COUNT,
    }


class FieldControl:
    def __init__(self, spec: FieldSpec):
        self._spec = spec
        self._control: Union[ft.TextField, ft.Dropdown]
        self._sub_controls: dict[str, Optional[FieldControl]] = {}
        self._multi_fields: list[FieldControl] = []
        self._selected: dict[str, bool] = {}
        self._custom_values = []
        self._custom_selected = {"index": None}

        self.view = self._create_view()

    def parse(self):
        raw_value = self._raw_value()
        match self._spec.kind:
            case FieldKind.VAL | FieldKind.TEXT | FieldKind.LONGTEXT:
                if not self._spec.legal(raw_value):
                    raise ValueError(f"{self._spec.label} 输入无效")
                return self._spec.parse(raw_value)
            case FieldKind.CHOICE:
                return self._spec.parse(raw_value)
            case FieldKind.OPTION:
                sub_control = (
                    self._sub_controls.get(raw_value) if raw_value is not None else None
                )
                sub_value = None if sub_control is None else sub_control.parse()
                return self._spec.parse((raw_value, sub_value))
            case FieldKind.MULTI_VAL:
                parsed_values = [
                    sub_control.parse() for sub_control in self._multi_fields
                ]
                if not self._spec.legal(raw_value):
                    raise ValueError(f"{self._spec.label} 输入无效")
                return self._spec.parse(parsed_values)
            case FieldKind.MULTI_CHOICE:
                return self._spec.parse(raw_value)
            case _:
                raise ValueError(
                    f"Unknown kind: {self._spec.kind} of {self._spec.label}"
                )

    def _raw_value(self):
        match self._spec.kind:
            case FieldKind.VAL | FieldKind.TEXT | FieldKind.LONGTEXT:
                return self._control.value
            case FieldKind.CHOICE:
                return self._control.value
            case FieldKind.OPTION:
                return self._control.value
            case FieldKind.MULTI_VAL:
                return [sub_control._raw_value() for sub_control in self._multi_fields]
            case FieldKind.MULTI_CHOICE:
                values = [key for key, enabled in self._selected.items() if enabled]
                values.extend(self._custom_values)
                return values
            case _:
                raise ValueError(
                    f"Unknown kind: {self._spec.kind} of {self._spec.label}"
                )

    def _create_view(self):
        match self._spec.kind:
            case FieldKind.CHOICE:
                return self._create_choice_view()
            case FieldKind.MULTI_CHOICE:
                return self._create_multi_choice_view()
            case FieldKind.OPTION:
                return self._create_option_view()
            case FieldKind.MULTI_VAL:
                return self._create_multi_value_view()
            case _:
                return self._create_scalar_view()

    def _create_scalar_view(self):
        is_long = self._spec.kind == FieldKind.LONGTEXT
        self._control = ft.TextField(
            label=self._spec.label,
            value="" if self._spec.default is None else self._spec.default,
            tooltip=self._spec.hint,
            multiline=is_long,
            min_lines=FieldControlLayout.LONGTEXT_MIN_LINES if is_long else None,
            max_lines=FieldControlLayout.LONGTEXT_MAX_LINES if is_long else None,
            keyboard_type=(
                ft.KeyboardType.NUMBER
                if self._spec.kind == FieldKind.VAL
                else ft.KeyboardType.TEXT
            ),
            expand=True,
        )
        return self._control

    def _create_choice_view(self):
        assert self._spec.choices is not None

        self._control = ft.Dropdown(
            label=self._spec.label,
            value=self._spec.default,
            options=[self._dropdown_option(choice) for choice in self._spec.choices],
            tooltip=self._spec.hint,
            expand=True,
        )
        return self._control

    def _create_option_view(self):
        assert self._spec.options is not None
        assert self._spec.default is None or self._spec.default in [
            label for label, _ in self._spec.options
        ]

        self._control = ft.Dropdown(
            value=self._spec.default,
            options=[ft.dropdown.Option(label) for label, _ in self._spec.options],
            tooltip=self._spec.hint,
            expand=True,
        )

        sub_containers: dict[str, ft.Container] = {}
        controls: list[ft.BaseControl] = [self._control]

        for label, sub_spec in self._spec.options:
            if sub_spec is None:
                self._sub_controls[label] = None
                continue
            sub_control = FieldControl(sub_spec)
            container = ft.Container(
                content=sub_control.view, visible=label == self._spec.default
            )
            self._sub_controls[label] = sub_control
            sub_containers[label] = container
            controls.append(container)

        def update_visible(_event=None):
            for label, container in sub_containers.items():
                container.visible = label == self._control.value
                container.update()

        self._control.on_select = update_visible
        return self._field_group(controls)

    def _create_multi_value_view(self):
        assert self._spec.multi is not None

        sub_containers = []
        defaults = (
            self._spec.default
            if isinstance(self._spec.default, (list, tuple))
            else []
        )
        for index, child_spec in enumerate(self._spec.multi):
            if index < len(defaults):
                default = defaults[index]
                child_spec = replace(
                    child_spec,
                    default="" if default is None else str(default),
                )
            sub_control = FieldControl(child_spec)
            self._multi_fields.append(sub_control)
            sub_containers.append(
                ft.Container(
                    content=sub_control.view, col=FieldControlLayout.QUARTER_COL
                )
            )

        return self._field_group(
            [
                ft.ResponsiveRow(
                    controls=sub_containers,
                    spacing=FieldControlLayout.GAP,
                    run_spacing=FieldControlLayout.GAP,
                )
            ]
        )

    def _create_multi_choice_view(self):
        assert self._spec.choices is not None

        choices = self._spec.choices
        page_size = FieldControlLayout.MULTI_CHOICE_PAGE_SIZE
        page = {"index": 0}
        default_values = (
            list(self._spec.default)
            if isinstance(self._spec.default, (list, tuple, set))
            else ([] if self._spec.default in (None, "") else [str(self._spec.default)])
        )
        known_values = {self._choice_value(choice) for choice in choices}
        self._selected = {
            self._choice_value(choice): self._choice_value(choice) in default_values
            for choice in choices
        }
        self._custom_values = [
            value
            for value in default_values
            if value not in known_values and self._spec.allow_custom
        ]
        list_column = ft.Column(spacing=FieldControlLayout.GAP_DENSE)
        page_label = ft.Text()
        selected_preview = ft.Text(color=COLORS.ON_SURFACE_VARIANT)
        custom_input = ft.TextField(label="自定义选项", expand=True)
        custom_list = ft.Column(spacing=FieldControlLayout.GAP_DENSE)
        custom_list_container = ft.Container(
            content=custom_list,
            border=ft.border.all(
                FieldControlLayout.BORDER_WIDTH, COLORS.OUTLINE_VARIANT
            ),
            border_radius=FieldControlLayout.GROUP_RADIUS,
            padding=FieldControlLayout.GAP_DENSE,
            visible=False,
        )

        def refresh_preview(do_update=True):
            values = [
                value for value, enabled in self._selected.items() if enabled
            ] + self._custom_values
            selected_preview.value = (
                "已选择：" + ", ".join(values) if values else "未选择"
            )
            if do_update:
                selected_preview.update()

        def select_custom_value(index):
            self._custom_selected["index"] = index
            custom_input.value = self._custom_values[index]
            custom_input.update()
            render_custom_values()

        def render_custom_values(do_update=True):
            custom_list_container.visible = bool(self._custom_values)
            custom_list.controls = [
                ft.ListTile(
                    title=ft.Text(value),
                    selected=self._custom_selected["index"] == index,
                    on_click=lambda _event, i=index: select_custom_value(i),
                )
                for index, value in enumerate(self._custom_values)
            ]
            if do_update:
                custom_list_container.update()
                custom_list.update()
            refresh_preview(do_update)

        def add_custom_value(_event=None):
            value = custom_input.value.strip()
            if not value:
                return
            if not self._spec.legal(value):
                custom_input.error_text = "输入无效"
                custom_input.update()
                return
            custom_input.error_text = None
            if value not in self._custom_values:
                self._custom_values.append(value)
            custom_input.value = ""
            custom_input.update()
            render_custom_values()

        def edit_custom_value(_event=None):
            index = self._custom_selected["index"]
            value = custom_input.value.strip()
            if index is None or not value:
                return
            if not self._spec.legal(value):
                custom_input.error_text = "输入无效"
                custom_input.update()
                return
            if value in self._custom_values and self._custom_values[index] != value:
                return
            custom_input.error_text = None
            self._custom_values[index] = value
            self._custom_selected["index"] = None
            custom_input.value = ""
            custom_input.update()
            render_custom_values()

        def delete_custom_value(_event=None):
            index = self._custom_selected["index"]
            if index is None:
                return
            del self._custom_values[index]
            self._custom_selected["index"] = None
            custom_input.value = ""
            custom_input.update()
            render_custom_values()

        def render_page(do_update=True):
            start = page["index"] * page_size
            current = choices[start : start + page_size]
            list_column.controls = []
            for choice in current:
                value = self._choice_value(choice)
                checkbox = ft.Checkbox(
                    label=value,
                    value=self._selected[value],
                    tooltip=self._choice_hint(choice),
                    on_change=lambda event, key=value: set_selected(
                        key, event.control.value
                    ),
                )
                list_column.controls.append(checkbox)
            total = self._page_count(len(choices), page_size)
            page_label.value = f"{page['index'] + 1} / {total}"
            if do_update:
                list_column.update()
                page_label.update()
            refresh_preview(do_update)

        def set_selected(key, value):
            self._selected[key] = value
            refresh_preview()

        def previous_page(_event=None):
            if page["index"] > 0:
                page["index"] -= 1
                render_page()

        def next_page(_event=None):
            total = self._page_count(len(choices), page_size)
            if page["index"] < total - 1:
                page["index"] += 1
                render_page()

        custom_editor = ft.Column(
            controls=[
                ft.ResponsiveRow(
                    controls=[
                        ft.Container(
                            content=custom_input,
                            col=FieldControlLayout.ACTION_INPUT_COL,
                        ),
                        ft.Container(
                            content=ft.ElevatedButton(
                                "添加", on_click=add_custom_value, expand=True
                            ),
                            col=FieldControlLayout.ACTION_BUTTON_COL,
                        ),
                        ft.Container(
                            content=ft.ElevatedButton(
                                "编辑", on_click=edit_custom_value, expand=True
                            ),
                            col=FieldControlLayout.ACTION_BUTTON_COL,
                        ),
                        ft.Container(
                            content=ft.ElevatedButton(
                                "删除", on_click=delete_custom_value, expand=True
                            ),
                            col=FieldControlLayout.ACTION_BUTTON_COL,
                        ),
                    ],
                    spacing=FieldControlLayout.GAP,
                    run_spacing=FieldControlLayout.GAP,
                ),
                custom_list_container,
            ],
            visible=bool(self._spec.allow_custom),
            spacing=FieldControlLayout.GAP,
        )

        render_page(do_update=False)
        render_custom_values(do_update=False)
        return self._field_group(
            [
                list_column,
                ft.ResponsiveRow(
                    controls=[
                        ft.Container(
                            content=ft.ElevatedButton(
                                "上一页", on_click=previous_page, expand=True
                            ),
                            col=FieldControlLayout.THIRD_COL,
                        ),
                        ft.Container(
                            content=ft.Row(
                                [page_label], alignment=ft.MainAxisAlignment.CENTER
                            ),
                            col=FieldControlLayout.THIRD_COL,
                        ),
                        ft.Container(
                            content=ft.ElevatedButton(
                                "下一页", on_click=next_page, expand=True
                            ),
                            col=FieldControlLayout.THIRD_COL,
                        ),
                    ],
                    spacing=FieldControlLayout.GAP,
                    run_spacing=FieldControlLayout.GAP,
                ),
                custom_editor,
                selected_preview,
            ]
        )

    def _field_group(self, controls):
        return ft.Container(
            padding=FieldControlLayout.GROUP_PADDING,
            border=ft.border.all(
                FieldControlLayout.BORDER_WIDTH, COLORS.OUTLINE_VARIANT
            ),
            border_radius=FieldControlLayout.GROUP_RADIUS,
            content=ft.Column(
                controls=[
                    ft.Text(
                        self._spec.label,
                        tooltip=self._spec.hint,
                        weight=ft.FontWeight.BOLD,
                    ),
                    *controls,
                ],
                spacing=FieldControlLayout.GAP,
            ),
        )

    def _dropdown_option(self, choice):
        if isinstance(choice, tuple):
            return ft.dropdown.Option(key=choice[0], text=choice[1])
        return ft.dropdown.Option(choice)

    def _choice_value(self, choice):
        return choice[0] if isinstance(choice, tuple) else choice

    def _choice_hint(self, choice):
        return choice[1] if isinstance(choice, tuple) else None

    def _page_count(self, item_count, page_size):
        return max(
            FieldControlLayout.MIN_PAGE_COUNT,
            (item_count + page_size - FieldControlLayout.MIN_PAGE_COUNT) // page_size,
        )
