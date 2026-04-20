import json
from dataclasses import replace

import flet as ft

from .field_control import FieldControl
from .schemas import (
    ENTITY_FIELD_DEFS,
    ENTITY_TYPE_FIELDS,
    ENTITY_TYPES,
    FieldKind,
    FieldSpec,
    STAR_TYPES,
)


class EntityEditor:
    def __init__(self, page, entity=None, entity_index=None, entities=None, save_callback=None):
        self.page = page
        self.entity = entity
        self.entity_index = entity_index
        self.entities = entities or []
        self.save_callback = save_callback
        self.controls = {}
        self.entity_type_ids = [entity_type for entity_type, _label in ENTITY_TYPES]
        current_type = self._editor_type(entity)
        self.type_dropdown = ft.Dropdown(
            label="实体类型",
            value=self._format_entity_type(current_type),
            options=[ft.dropdown.Option(self._format_entity_type(entity_type)) for entity_type in self.entity_type_ids],
            width=260,
        )
        self.type_dropdown.on_select = lambda _event: self._render_fields()
        self.fields = ft.ListView(height=420, spacing=8)
        self.dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("编辑实体"),
            content=ft.Container(
                width=760,
                height=560,
                content=ft.Column(
                    controls=[self.type_dropdown, self.fields],
                    spacing=10,
                ),
            ),
            actions=[
                ft.TextButton("取消", on_click=self._close),
                ft.ElevatedButton("保存", on_click=self._save),
            ],
        )
        self._render_fields()
        page.show_dialog(self.dialog)

    def _editor_type(self, entity):
        if not entity:
            return self.entity_type_ids[0]
        entity_id = entity.get("entity", "")
        if entity_id in self.entity_type_ids and entity_id != "custom":
            return entity_id
        return "custom"

    def _format_entity_type(self, entity_type):
        return f"{dict(ENTITY_TYPES).get(entity_type, entity_type)} ({entity_type})"

    def _parse_entity_type(self):
        for entity_type in self.entity_type_ids:
            if self.type_dropdown.value == self._format_entity_type(entity_type):
                return entity_type
        return self.type_dropdown.value

    def _render_fields(self):
        selected_type = self._parse_entity_type()
        self.controls = {}
        rows = []
        for field in ENTITY_TYPE_FIELDS[selected_type]:
            spec = ENTITY_FIELD_DEFS[field]
            value = self._existing_value(selected_type, field)
            control = self._create_control(field, spec, value, selected_type)
            self.controls[field] = control
            rows.append(control["view"])
        self.fields.controls = rows
        if self._is_fields_mounted():
            self.fields.update()

    def _is_fields_mounted(self):
        try:
            return self.fields.page is not None
        except RuntimeError:
            return False

    def _existing_value(self, selected_type, field):
        if not self.entity:
            return None
        if selected_type == "custom" and field == "customEntityId":
            return self.entity.get("entity")
        return self.entity.get(field)

    def _create_control(self, field, spec, value, entity_type):
        if field == "focus":
            return self._create_focus_control(value)
        if entity_type == "star" and field == "type":
            spec = self._star_type_spec(spec)
        elif field == "type" and spec.kind == FieldKind.MULTI_CHOICE:
            spec = FieldSpec(
                label=spec.label,
                kind=FieldKind.TEXT,
                hint=spec.hint,
                parse=lambda raw: (raw or "").strip() or None,
            )

        field_control = FieldControl(self._spec_with_value(spec, value))
        return {"kind": "field", "view": field_control.view, "control": field_control}

    def _spec_with_value(self, spec, value):
        if value is None:
            return spec
        return replace(spec, default=self._default_value(spec, value))

    def _default_value(self, spec, value):
        if spec.kind == FieldKind.CHOICE and isinstance(value, bool):
            return str(value).lower()
        if spec.kind == FieldKind.LONGTEXT:
            return self._text_area_value(value)
        if spec.kind == FieldKind.TEXT:
            return self._text_value(value)
        if spec.kind == FieldKind.MULTI_CHOICE:
            return value if isinstance(value, list) else [value]
        if spec.kind == FieldKind.MULTI_VAL:
            return value if isinstance(value, list) else None
        return "" if value is None else str(value)

    def _star_type_spec(self, spec):
        return replace(
            spec,
            kind=FieldKind.MULTI_CHOICE,
            choices=STAR_TYPES,
            allow_custom=True,
        )

    def _create_focus_control(self, value):
        options = self._focus_options()
        selected_index, lagrange_value = self._normalize_focus(value)
        option_keys = [str(index) for index, _label in options]
        selected_key = str(selected_index) if selected_index is not None else ""
        if selected_key not in option_keys:
            selected_key = ""
        spec = ENTITY_FIELD_DEFS["focus"]
        dropdown = ft.Dropdown(
            label=spec.label,
            value=selected_key,
            options=[
                ft.dropdown.Option(key="", text="不指定轨道焦点"),
                *[
                    ft.dropdown.Option(key=str(index), text=label)
                    for index, label in options
                ],
            ],
            tooltip=spec.hint,
            expand=True,
        )
        lagrange_field = ft.TextField(
            label="拉格朗日点位置",
            value=lagrange_value,
            tooltip="可选整数；填写后导出为 [轨道焦点索引, 拉格朗日点位置]",
            keyboard_type=ft.KeyboardType.NUMBER,
            expand=True,
            visible=selected_key != "",
        )
        dropdown.on_select = lambda _event: self._update_lagrange_field(
            dropdown, lagrange_field
        )
        return {
            "kind": "focus",
            "view": ft.Column([dropdown, lagrange_field], spacing=8),
            "control": dropdown,
            "lagrange": lagrange_field,
            "options": {str(index): index for index, _label in options},
        }

    def _update_lagrange_field(self, dropdown, lagrange_field):
        lagrange_field.visible = dropdown.value not in (None, "")
        if not lagrange_field.visible:
            lagrange_field.value = ""
        lagrange_field.update()

    def _create_star_type_control(self, value):
        selected = value if isinstance(value, list) else ([value] if value else [])
        star_type_ids = [star_type for star_type, _label in STAR_TYPES]
        selected = [item for item in selected if item in star_type_ids]
        checks = {}
        controls = []
        for star_type, label in STAR_TYPES:
            checkbox = ft.Checkbox(
                label=f"{label} ({star_type})",
                value=star_type in selected,
                tooltip=f"{label}\n类型 ID: {star_type}",
            )
            checks[star_type] = checkbox
            controls.append(checkbox)
        return {"kind": "star_type", "view": ft.Column(controls, spacing=2), "checks": checks}

    def _focus_options(self):
        max_index = len(self.entities) if self.entity_index is None else self.entity_index
        return [(index, self._focus_label(index)) for index in range(max_index) if index < len(self.entities)]

    def _focus_label(self, index):
        entity = self.entities[index]
        entity_type = entity.get("entity", "unknown")
        name = entity.get("name", "")
        suffix = f" - {name}" if name else ""
        return f"{index}: {dict(ENTITY_TYPES).get(entity_type, entity_type)} ({entity_type}){suffix}"

    def _normalize_focus(self, value):
        if value in (None, ""):
            return None, ""
        if isinstance(value, list) and len(value) >= 2:
            return value[0], "" if value[1] is None else str(value[1])
        if isinstance(value, int):
            return value, ""
        try:
            return int(value), ""
        except (TypeError, ValueError):
            return None, ""

    def _text_area_value(self, value):
        if isinstance(value, list) and not value:
            return "[]"
        if isinstance(value, dict) and not value:
            return "{}"
        if isinstance(value, (list, dict)):
            return json.dumps(value, ensure_ascii=False, indent=2)
        return "" if value is None else str(value)

    def _text_value(self, value):
        if isinstance(value, (list, dict)):
            return json.dumps(value, ensure_ascii=False)
        return "" if value is None else str(value)

    def _save(self, _event=None):
        try:
            data = self._collect_data()
        except (json.JSONDecodeError, ValueError) as exc:
            self._show_error_dialog(f"输入错误：{exc}")
            return
        self.save_callback(data)
        self._close()

    def _show_error_dialog(self, message):
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("保存失败"),
            content=ft.Text(message),
            actions=[
                ft.TextButton("确定", on_click=lambda _event: self._close_dialog(dialog)),
            ],
        )
        self.page.show_dialog(dialog)

    def _close_dialog(self, dialog):
        dialog.open = False
        dialog.update()

    def _collect_data(self):
        selected_type = self._parse_entity_type()
        data = {
            "entity": self._parse_control("customEntityId", self.controls["customEntityId"])
            if selected_type == "custom"
            else selected_type
        }
        if not data["entity"]:
            raise ValueError("自定义实体 ID 不能为空")
        for field, control in self.controls.items():
            if field == "customEntityId":
                continue
            value = self._parse_control(field, control)
            if value is not None:
                data[field] = value
        return data

    def _parse_control(self, field, control):
        kind = control["kind"]
        if kind == "field":
            return control["control"].parse()
        if kind == FieldKind.CHOICE:
            return control["spec"].parse(control["control"].value)
        if kind == "star_type":
            selected = [star_type for star_type, checkbox in control["checks"].items() if checkbox.value]
            if not selected:
                return None
            return selected[0] if len(selected) == 1 else selected
        if kind == "focus":
            focus_key = control["control"].value
            lagrange_raw = (control["lagrange"].value or "").strip()
            if focus_key in (None, ""):
                if lagrange_raw:
                    raise ValueError("填写拉格朗日点位置前，请先选择轨道焦点")
                return None
            focus_index = control["options"][focus_key]
            if not lagrange_raw:
                return focus_index
            try:
                return [focus_index, int(lagrange_raw)]
            except ValueError as exc:
                raise ValueError("拉格朗日点位置必须是整数") from exc
        if kind == FieldKind.VAL:
            raw = (control["control"].value or "").strip()
            spec = control["spec"]
            if not spec.legal(raw):
                raise ValueError(f"{field} 输入无效")
            return spec.parse(raw)
        if kind == FieldKind.MULTI_VAL:
            raw_values = [(field_control.value or "").strip() for field_control in control["controls"]]
            if all(value == "" for value in raw_values):
                return None
            if any(value == "" for value in raw_values):
                raise ValueError(f"{field} 需要全部填写，或全部留空")
            spec = control["spec"]
            parsed_values = []
            for raw, child_spec in zip(raw_values, spec.multi or []):
                if not child_spec.legal(raw):
                    raise ValueError(f"{field}.{child_spec.label} 输入无效")
                parsed_values.append(child_spec.parse(raw))
            if not spec.legal(raw_values):
                raise ValueError(f"{field} 输入无效")
            return spec.parse(parsed_values)
        if kind in (FieldKind.TEXT, FieldKind.LONGTEXT):
            raw = (control["control"].value or "").strip()
            spec = control["spec"]
            if not spec.legal(raw):
                raise ValueError(f"{field} 输入无效")
            return spec.parse(raw)
        raw = (control["control"].value or "").strip()
        return raw or None

    def _close(self, _event=None):
        self.dialog.open = False
        self.dialog.update()
