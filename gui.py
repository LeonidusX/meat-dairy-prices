# -*- coding: utf-8 -*-
import wx
import wx.grid
from datetime import date

from database import get_conn


# ══════════════════════════════════════════════════════════════════════════════
#  ДИАЛОГ ВХОДА
# ══════════════════════════════════════════════════════════════════════════════

class LoginDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title="Вход в систему", size=(320, 180))
        self.user = None

        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        grid = wx.FlexGridSizer(2, 2, 8, 8)
        grid.Add(wx.StaticText(panel, label="Логин:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_login = wx.TextCtrl(panel, size=(180, -1))
        grid.Add(self.txt_login)
        grid.Add(wx.StaticText(panel, label="Пароль:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_pass = wx.TextCtrl(panel, style=wx.TE_PASSWORD, size=(180, -1))
        grid.Add(self.txt_pass)
        vbox.Add(grid, 0, wx.ALL, 12)

        btn_ok = wx.Button(panel, wx.ID_ANY, "Войти")
        btn_ok.SetDefault()
        vbox.Add(btn_ok, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        panel.SetSizer(vbox)

        btn_ok.Bind(wx.EVT_BUTTON, self.on_login)
        self.Bind(wx.EVT_CLOSE, lambda e: self.EndModal(wx.ID_CANCEL))

    def on_login(self, event):
        login = self.txt_login.GetValue().strip()
        password = self.txt_pass.GetValue().strip()
        try:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute(
                "SELECT id_user, full_name, role FROM users "
                "WHERE login=%s AND password_hash=%s", (login, password)
            )
            row = cur.fetchone()
            cur.close(); conn.close()
            if row:
                self.user = {"id": row[0], "name": row[1], "role": row[2]}
                self.EndModal(wx.ID_OK)
            else:
                wx.MessageBox("Неверный логин или пароль.", "Ошибка", wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(str(e), "Ошибка подключения", wx.ICON_ERROR)


# ══════════════════════════════════════════════════════════════════════════════
#  ВСПОМОГАТЕЛЬНАЯ ПАНЕЛЬ С ТАБЛИЦЕЙ
# ══════════════════════════════════════════════════════════════════════════════

class GridPanel(wx.Panel):
    """Переиспользуемая панель: Grid + строка поиска + статус-бар."""

    def __init__(self, parent, columns):
        """columns: list of (label, width)"""
        super().__init__(parent)
        self.columns = columns
        self._col_labels = [lbl for lbl, _ in columns]

        vbox = wx.BoxSizer(wx.VERTICAL)

        # строка поиска
        hbox = wx.BoxSizer(wx.HORIZONTAL)
        hbox.Add(wx.StaticText(self, label="Поиск:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        self.txt_search = wx.TextCtrl(self, size=(200, -1), style=wx.TE_PROCESS_ENTER)
        self.btn_search = wx.Button(self, label="Найти", size=(70, -1))
        hbox.Add(self.txt_search, 0, wx.RIGHT, 4)
        hbox.Add(self.btn_search)
        vbox.Add(hbox, 0, wx.ALL, 6)
        self.txt_search.Bind(wx.EVT_TEXT_ENTER, lambda e: self.btn_search.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.wxEVT_COMMAND_BUTTON_CLICKED, self.btn_search.GetId())))

        # таблица
        self.grid = wx.grid.Grid(self)
        self.grid.CreateGrid(0, len(columns))
        self.grid.SetRowLabelSize(30)
        self.grid.SetSelectionMode(wx.grid.Grid.SelectRows)
        for i, (lbl, w) in enumerate(columns):
            self.grid.SetColLabelValue(i, lbl)
            self.grid.SetColSize(i, w)
        self.grid.EnableEditing(False)
        self.grid.SetSelectionBackground(wx.Colour(180, 210, 255))
        self.grid.SetSelectionForeground(wx.Colour(0, 0, 0))
        vbox.Add(self.grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        # статус-бар
        hbox_status = wx.BoxSizer(wx.HORIZONTAL)
        self.lbl_count    = wx.StaticText(self, label="Записей: 0")
        self.lbl_selected = wx.StaticText(self, label="")
        self.lbl_count.SetForegroundColour(wx.Colour(100, 100, 120))
        self.lbl_selected.SetForegroundColour(wx.Colour(30, 80, 180))
        hbox_status.Add(self.lbl_count, 0, wx.RIGHT, 16)
        hbox_status.Add(self.lbl_selected, 0)
        vbox.Add(hbox_status, 0, wx.LEFT | wx.TOP | wx.BOTTOM, 6)

        self.SetSizer(vbox)
        self.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self._on_cell_select)

    def _on_cell_select(self, e):
        row = e.GetRow()
        if row >= 0 and self.grid.GetNumberRows() > 0:
            # берём второй столбец (первый — ID) как имя записи
            col = 1 if self.grid.GetNumberCols() > 1 else 0
            name = self.grid.GetCellValue(row, col)
            self.lbl_selected.SetLabel(f"Выбрано: {name}")
        else:
            self.lbl_selected.SetLabel("")
        e.Skip()

    def load(self, rows):
        self.grid.ClearGrid()
        cur_rows = self.grid.GetNumberRows()
        if cur_rows < len(rows):
            self.grid.AppendRows(len(rows) - cur_rows)
        elif cur_rows > len(rows):
            self.grid.DeleteRows(0, cur_rows - len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.grid.SetCellValue(r, c, str(val) if val is not None else "")
        self.lbl_count.SetLabel(f"Записей: {len(rows)}")
        self.lbl_selected.SetLabel("")

    def get_selected_id(self):
        row = self.grid.GetGridCursorRow()
        if row < 0 or self.grid.GetNumberRows() == 0:
            return None
        val = self.grid.GetCellValue(row, 0)
        return int(val) if val else None


# ══════════════════════════════════════════════════════════════════════════════
#  ДИАЛОГИ РЕДАКТИРОВАНИЯ
# ══════════════════════════════════════════════════════════════════════════════

def make_form(parent, title, fields, values=None):
    """fields: list of (label, key). values: dict key->str. Returns dialog."""
    dlg = wx.Dialog(parent, title=title, size=(520, 80 + len(fields) * 50))
    panel = wx.Panel(dlg)
    vbox = wx.BoxSizer(wx.VERTICAL)
    grid = wx.FlexGridSizer(len(fields), 2, 10, 10)
    grid.AddGrowableCol(1)
    ctrls = {}
    for lbl, key in fields:
        grid.Add(wx.StaticText(panel, label=lbl + ":"), 0, wx.ALIGN_CENTER_VERTICAL)
        tc = wx.TextCtrl(panel, size=(320, 28))
        if values and key in values:
            tc.SetValue(str(values[key]) if values[key] is not None else "")
        grid.Add(tc, 0, wx.EXPAND)
        ctrls[key] = tc
    vbox.Add(grid, 0, wx.ALL, 14)
    btns = wx.StdDialogButtonSizer()
    btn_ok = wx.Button(panel, wx.ID_OK)
    btn_ok.SetDefault()
    btns.AddButton(btn_ok)
    btns.AddButton(wx.Button(panel, wx.ID_CANCEL))
    btns.Realize()
    vbox.Add(btns, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
    panel.SetSizer(vbox)
    dlg.ctrls = ctrls
    return dlg


def make_action_buttons(parent):
    """Возвращает (btn_add, btn_edit, btn_del) с цветовым оформлением."""
    btn_add  = wx.Button(parent, label="+ Добавить")
    btn_edit = wx.Button(parent, label="✎ Изменить")
    btn_del  = wx.Button(parent, label="✕ Удалить")

    btn_add.SetBackgroundColour(wx.Colour(220, 240, 220))
    btn_add.SetForegroundColour(wx.Colour(30, 100, 30))

    btn_edit.SetBackgroundColour(wx.Colour(220, 232, 255))
    btn_edit.SetForegroundColour(wx.Colour(30, 70, 180))

    btn_del.SetBackgroundColour(wx.Colour(255, 220, 220))
    btn_del.SetForegroundColour(wx.Colour(180, 30, 30))

    for b in (btn_add, btn_edit, btn_del):
        b.SetMinSize((100, 28))

    return btn_add, btn_edit, btn_del


# ══════════════════════════════════════════════════════════════════════════════
#  ВКЛАДКИ
# ══════════════════════════════════════════════════════════════════════════════

class RegionsTab(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.gp = GridPanel(self, [("ID", 50), ("Город", 150), ("Область", 200)])
        btn_box = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_add, self.btn_edit, self.btn_del = make_action_buttons(self)
        for b in (self.btn_add, self.btn_edit, self.btn_del):
            btn_box.Add(b, 0, wx.RIGHT, 4)
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(self.gp, 1, wx.EXPAND)
        vbox.Add(btn_box, 0, wx.ALL, 6)
        self.SetSizer(vbox)

        self.gp.btn_search.Bind(wx.EVT_BUTTON, self.on_search)
        self.btn_add.Bind(wx.EVT_BUTTON, self.on_add)
        self.btn_edit.Bind(wx.EVT_BUTTON, self.on_edit)
        self.btn_del.Bind(wx.EVT_BUTTON, self.on_del)
        self.btn_edit.Disable()
        self.btn_del.Disable()
        self.gp.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self._on_select)
        self.load()

    def load(self, phrase=""):
        conn = get_conn(); cur = conn.cursor()
        if phrase:
            cur.execute("SELECT id_region, city, oblast FROM region "
                        "WHERE city ILIKE %s OR oblast ILIKE %s ORDER BY id_region",
                        (f"%{phrase}%", f"%{phrase}%"))
        else:
            cur.execute("SELECT id_region, city, oblast FROM region ORDER BY id_region")
        self.gp.load(cur.fetchall())
        cur.close(); conn.close()

    def _on_select(self, e):
        has = self.gp.get_selected_id() is not None
        self.btn_edit.Enable(has)
        self.btn_del.Enable(has)
        e.Skip()

    def on_search(self, e):
        self.load(self.gp.txt_search.GetValue().strip())

    def on_add(self, e):
        dlg = make_form(self, "Добавить регион", [("Город", "city"), ("Область", "oblast")])
        if dlg.ShowModal() == wx.ID_OK:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT add_region(%s,%s)",
                            (dlg.ctrls["city"].GetValue(), dlg.ctrls["oblast"].GetValue()))
                conn.commit(); cur.close(); conn.close()
                self.load()
            except Exception as ex:
                wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_edit(self, e):
        rid = self.gp.get_selected_id()
        if rid is None: return
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT city, oblast FROM region WHERE id_region=%s", (rid,))
        row = cur.fetchone(); cur.close(); conn.close()
        dlg = make_form(self, "Изменить регион",
                        [("Город", "city"), ("Область", "oblast")],
                        {"city": row[0], "oblast": row[1]})
        if dlg.ShowModal() == wx.ID_OK:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT update_region(%s,%s,%s)",
                            (rid, dlg.ctrls["city"].GetValue(), dlg.ctrls["oblast"].GetValue()))
                conn.commit(); cur.close(); conn.close()
                self.load()
            except Exception as ex:
                wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_del(self, e):
        rid = self.gp.get_selected_id()
        if rid is None: return
        if wx.MessageBox(f"Удалить регион ID={rid}?", "Подтверждение",
                         wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT delete_region(%s)", (rid,))
                conn.commit(); cur.close(); conn.close()
                self.load()
            except Exception as ex:
                wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)


class ProductsTab(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.gp = GridPanel(self, [("ID", 50), ("Название", 180), ("Сорт", 100), ("Группа", 160)])
        btn_box = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_add, self.btn_edit, self.btn_del = make_action_buttons(self)
        for b in (self.btn_add, self.btn_edit, self.btn_del):
            btn_box.Add(b, 0, wx.RIGHT, 4)
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(self.gp, 1, wx.EXPAND)
        vbox.Add(btn_box, 0, wx.ALL, 6)
        self.SetSizer(vbox)

        self.gp.btn_search.Bind(wx.EVT_BUTTON, self.on_search)
        self.btn_add.Bind(wx.EVT_BUTTON, self.on_add)
        self.btn_edit.Bind(wx.EVT_BUTTON, self.on_edit)
        self.btn_del.Bind(wx.EVT_BUTTON, self.on_del)
        self.btn_edit.Disable()
        self.btn_del.Disable()
        self.gp.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self._on_select)
        self.load()

    def load(self, phrase=""):
        conn = get_conn(); cur = conn.cursor()
        if phrase:
            cur.execute("SELECT * FROM search_products(%s)", (phrase,))
        else:
            cur.execute("SELECT id_product, name, grade, product_group "
                        "FROM product ORDER BY id_product")
        self.gp.load(cur.fetchall())
        cur.close(); conn.close()

    def _on_select(self, e):
        has = self.gp.get_selected_id() is not None
        self.btn_edit.Enable(has)
        self.btn_del.Enable(has)
        e.Skip()

    def on_search(self, e): self.load(self.gp.txt_search.GetValue().strip())

    def on_add(self, e):
        fields = [("Название", "name"), ("Сорт", "grade"), ("Группа", "group")]
        dlg = make_form(self, "Добавить продукт", fields)
        if dlg.ShowModal() == wx.ID_OK:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT add_product(%s,%s,%s)",
                            (dlg.ctrls["name"].GetValue(),
                             dlg.ctrls["grade"].GetValue(),
                             dlg.ctrls["group"].GetValue()))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_edit(self, e):
        pid = self.gp.get_selected_id()
        if pid is None: return
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT name, grade, product_group FROM product WHERE id_product=%s", (pid,))
        row = cur.fetchone(); cur.close(); conn.close()
        fields = [("Название", "name"), ("Сорт", "grade"), ("Группа", "group")]
        dlg = make_form(self, "Изменить продукт", fields,
                        {"name": row[0], "grade": row[1], "group": row[2]})
        if dlg.ShowModal() == wx.ID_OK:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT update_product(%s,%s,%s,%s)",
                            (pid, dlg.ctrls["name"].GetValue(),
                             dlg.ctrls["grade"].GetValue(),
                             dlg.ctrls["group"].GetValue()))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_del(self, e):
        pid = self.gp.get_selected_id()
        if pid is None: return
        if wx.MessageBox(f"Удалить продукт ID={pid}?", "Подтверждение",
                         wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT delete_product(%s)", (pid,))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)


class CombinesTab(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        cols = [("ID", 40), ("Название", 160), ("Адрес", 160),
                ("Телефон", 100), ("Город", 90), ("Область", 100)]
        self.gp = GridPanel(self, cols)
        btn_box = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_add, self.btn_edit, self.btn_del = make_action_buttons(self)
        for b in (self.btn_add, self.btn_edit, self.btn_del):
            btn_box.Add(b, 0, wx.RIGHT, 4)
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(self.gp, 1, wx.EXPAND)
        vbox.Add(btn_box, 0, wx.ALL, 6)
        self.SetSizer(vbox)

        self.gp.btn_search.Bind(wx.EVT_BUTTON, self.on_search)
        self.btn_add.Bind(wx.EVT_BUTTON, self.on_add)
        self.btn_edit.Bind(wx.EVT_BUTTON, self.on_edit)
        self.btn_del.Bind(wx.EVT_BUTTON, self.on_del)
        self.btn_edit.Disable()
        self.btn_del.Disable()
        self.gp.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self._on_select)
        self.load()

    def load(self, phrase=""):
        conn = get_conn(); cur = conn.cursor()
        sql = ("SELECT c.id_combine, c.name, c.address, c.phone, r.city, r.oblast "
               "FROM combine c LEFT JOIN region r USING(id_region) ")
        if phrase:
            cur.execute(sql + "WHERE c.name ILIKE %s ORDER BY c.id_combine", (f"%{phrase}%",))
        else:
            cur.execute(sql + "ORDER BY c.id_combine")
        self.gp.load(cur.fetchall())
        cur.close(); conn.close()

    def _on_select(self, e):
        has = self.gp.get_selected_id() is not None
        self.btn_edit.Enable(has)
        self.btn_del.Enable(has)
        e.Skip()

    def on_search(self, e): self.load(self.gp.txt_search.GetValue().strip())

    def on_add(self, e):
        fields = [("Название", "name"), ("Адрес", "address"), ("Телефон", "phone"),
                  ("ФИО контакта", "contact"), ("Должность", "position"), ("ID региона", "region")]
        dlg = make_form(self, "Добавить комбинат", fields)
        if dlg.ShowModal() == wx.ID_OK:
            try:
                rid = dlg.ctrls["region"].GetValue().strip()
                rid = int(rid) if rid else None
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT add_combine(%s,%s,%s,%s,%s,%s)",
                            (dlg.ctrls["name"].GetValue(), dlg.ctrls["address"].GetValue(),
                             dlg.ctrls["phone"].GetValue(), dlg.ctrls["contact"].GetValue(),
                             dlg.ctrls["position"].GetValue(), rid))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_edit(self, e):
        cid = self.gp.get_selected_id()
        if cid is None: return
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT name, address, phone, contact_name, contact_position, id_region "
                    "FROM combine WHERE id_combine=%s", (cid,))
        row = cur.fetchone(); cur.close(); conn.close()
        fields = [("Название", "name"), ("Адрес", "address"), ("Телефон", "phone"),
                  ("ФИО контакта", "contact"), ("Должность", "position"), ("ID региона", "region")]
        vals = dict(zip(["name","address","phone","contact","position","region"], row))
        dlg = make_form(self, "Изменить комбинат", fields, vals)
        if dlg.ShowModal() == wx.ID_OK:
            try:
                rid = dlg.ctrls["region"].GetValue().strip()
                rid = int(rid) if rid else None
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT update_combine(%s,%s,%s,%s,%s,%s,%s)",
                            (cid, dlg.ctrls["name"].GetValue(), dlg.ctrls["address"].GetValue(),
                             dlg.ctrls["phone"].GetValue(), dlg.ctrls["contact"].GetValue(),
                             dlg.ctrls["position"].GetValue(), rid))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_del(self, e):
        cid = self.gp.get_selected_id()
        if cid is None: return
        if wx.MessageBox(f"Удалить комбинат ID={cid}?", "Подтверждение",
                         wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT delete_combine(%s)", (cid,))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)


class PricesTab(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        cols = [("ID", 45), ("Продукт", 160), ("Комбинат", 160),
                ("Дата", 90), ("Закупочная", 90), ("Отпускная", 90)]
        self.gp = GridPanel(self, cols)
        btn_box = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_add, self.btn_edit, self.btn_del = make_action_buttons(self)
        for b in (self.btn_add, self.btn_edit, self.btn_del):
            btn_box.Add(b, 0, wx.RIGHT, 4)
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(self.gp, 1, wx.EXPAND)
        vbox.Add(btn_box, 0, wx.ALL, 6)
        self.SetSizer(vbox)

        self.gp.btn_search.Bind(wx.EVT_BUTTON, self.on_search)
        self.btn_add.Bind(wx.EVT_BUTTON, self.on_add)
        self.btn_edit.Bind(wx.EVT_BUTTON, self.on_edit)
        self.btn_del.Bind(wx.EVT_BUTTON, self.on_del)
        self.btn_edit.Disable()
        self.btn_del.Disable()
        self.gp.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self._on_select)
        self.load()

    def load(self, phrase=""):
        conn = get_conn(); cur = conn.cursor()
        sql = ("SELECT ph.id_price, p.name, c.name, ph.date_recorded, "
               "ph.purchase_price, ph.sale_price "
               "FROM price_history ph "
               "JOIN product p USING(id_product) JOIN combine c USING(id_combine) ")
        if phrase:
            cur.execute(sql + "WHERE p.name ILIKE %s ORDER BY ph.id_price LIMIT 100",
                        (f"%{phrase}%",))
        else:
            cur.execute(sql + "ORDER BY ph.id_price LIMIT 100")
        self.gp.load(cur.fetchall())
        cur.close(); conn.close()

    def _on_select(self, e):
        has = self.gp.get_selected_id() is not None
        self.btn_edit.Enable(has)
        self.btn_del.Enable(has)
        e.Skip()

    def on_search(self, e): self.load(self.gp.txt_search.GetValue().strip())

    def on_add(self, e):
        fields = [("ID продукта", "pid"), ("ID комбината", "cid"),
                  ("Дата (ГГГГ-ММ-ДД)", "date"),
                  ("Закупочная цена", "purchase"), ("Отпускная цена", "sale")]
        dlg = make_form(self, "Добавить запись о цене", fields)
        if dlg.ShowModal() == wx.ID_OK:
            try:
                dt = dlg.ctrls["date"].GetValue().strip() or None
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT add_price(%s,%s,%s,%s,%s)",
                            (int(dlg.ctrls["pid"].GetValue()),
                             int(dlg.ctrls["cid"].GetValue()),
                             dt,
                             float(dlg.ctrls["purchase"].GetValue()),
                             float(dlg.ctrls["sale"].GetValue())))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_edit(self, e):
        price_id = self.gp.get_selected_id()
        if price_id is None: return
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT purchase_price, sale_price FROM price_history WHERE id_price=%s",
                    (price_id,))
        row = cur.fetchone(); cur.close(); conn.close()
        fields = [("Закупочная цена", "purchase"), ("Отпускная цена", "sale")]
        dlg = make_form(self, "Изменить цену", fields,
                        {"purchase": row[0], "sale": row[1]})
        if dlg.ShowModal() == wx.ID_OK:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT update_price(%s,%s,%s)",
                            (price_id,
                             float(dlg.ctrls["purchase"].GetValue()),
                             float(dlg.ctrls["sale"].GetValue())))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_del(self, e):
        price_id = self.gp.get_selected_id()
        if price_id is None: return
        if wx.MessageBox(f"Удалить запись ID={price_id}?", "Подтверждение",
                         wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT delete_price(%s)", (price_id,))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)


# ══════════════════════════════════════════════════════════════════════════════
#  ВКЛАДКА АНАЛИЗА ЦЕН
# ══════════════════════════════════════════════════════════════════════════════

class AnalysisTab(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        vbox = wx.BoxSizer(wx.VERTICAL)

        # --- выбор отчёта ---
        choices = [
            "1. Динамика цен на товар за период",
            "2. Цены предприятий на заданную дату",
            "3. Средние цены по регионам и видам продукции",
        ]
        hbox_top = wx.BoxSizer(wx.HORIZONTAL)
        hbox_top.Add(wx.StaticText(self, label="Отчёт:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self.choice = wx.Choice(self, choices=choices, size=(340, -1))
        self.choice.SetSelection(0)
        hbox_top.Add(self.choice, 0, wx.RIGHT, 8)
        self.btn_run = wx.Button(self, label="Сформировать")
        hbox_top.Add(self.btn_run)
        vbox.Add(hbox_top, 0, wx.ALL, 8)

        # --- параметры ---
        self.pnl_params = wx.Panel(self)
        self.params_sizer = wx.BoxSizer(wx.VERTICAL)
        self.pnl_params.SetSizer(self.params_sizer)
        vbox.Add(self.pnl_params, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # --- таблица результатов ---
        self.grid = wx.grid.Grid(self)
        self.grid.CreateGrid(0, 5)
        self.grid.EnableEditing(False)
        self.grid.SetRowLabelSize(30)
        vbox.Add(self.grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self.SetSizer(vbox)
        self.choice.Bind(wx.EVT_CHOICE, self.on_choice)
        self.btn_run.Bind(wx.EVT_BUTTON, self.on_run)
        self._build_params(0)

    # строим блок параметров под выбранный отчёт
    def _build_params(self, idx):
        for child in self.pnl_params.GetChildren():
            child.Destroy()
        sizer = self.params_sizer
        # clear sizer
        sizer.Clear()

        self.param_ctrls = {}
        hbox = wx.BoxSizer(wx.HORIZONTAL)

        if idx == 0:   # динамика
            hbox.Add(wx.StaticText(self.pnl_params, label="Товар:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
            self.param_ctrls["phrase"] = wx.TextCtrl(self.pnl_params, size=(140, -1))
            hbox.Add(self.param_ctrls["phrase"], 0, wx.RIGHT, 10)
            hbox.Add(wx.StaticText(self.pnl_params, label="С:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
            self.param_ctrls["date_from"] = wx.TextCtrl(self.pnl_params, size=(100, -1), value="2026-01-01")
            hbox.Add(self.param_ctrls["date_from"], 0, wx.RIGHT, 10)
            hbox.Add(wx.StaticText(self.pnl_params, label="По:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
            self.param_ctrls["date_to"] = wx.TextCtrl(self.pnl_params, size=(100, -1),
                                                       value=str(date.today()))
            hbox.Add(self.param_ctrls["date_to"])

        elif idx == 1:  # на дату
            hbox.Add(wx.StaticText(self.pnl_params, label="Дата (ГГГГ-ММ-ДД):"), 0,
                     wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
            self.param_ctrls["date"] = wx.TextCtrl(self.pnl_params, size=(120, -1),
                                                    value=str(date.today()))
            hbox.Add(self.param_ctrls["date"])

        # idx == 2: параметров нет

        sizer.Add(hbox, 0)
        self.pnl_params.Layout()
        self.Layout()

    def on_choice(self, e):
        self._build_params(self.choice.GetSelection())

    def _set_grid_cols(self, headers):
        self.grid.ClearGrid()
        cur_cols = self.grid.GetNumberCols()
        if cur_cols < len(headers):
            self.grid.AppendCols(len(headers) - cur_cols)
        elif cur_cols > len(headers):
            self.grid.DeleteCols(0, cur_cols - len(headers))
        for i, h in enumerate(headers):
            self.grid.SetColLabelValue(i, h)
            self.grid.SetColSize(i, 130)

    def _load_rows(self, rows):
        cur_rows = self.grid.GetNumberRows()
        if cur_rows < len(rows):
            self.grid.AppendRows(len(rows) - cur_rows)
        elif cur_rows > len(rows):
            self.grid.DeleteRows(0, cur_rows - len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.grid.SetCellValue(r, c, str(val) if val is not None else "")

    def on_run(self, e):
        idx = self.choice.GetSelection()
        try:
            conn = get_conn(); cur = conn.cursor()
            if idx == 0:
                phrase = self.param_ctrls["phrase"].GetValue().strip()
                df = self.param_ctrls["date_from"].GetValue().strip()
                dt = self.param_ctrls["date_to"].GetValue().strip()
                cur.execute(
                    "SELECT date_recorded, product_name, combine_name, "
                    "purchase_price, sale_price "
                    "FROM v_price_dynamics "
                    "WHERE product_name ILIKE %s "
                    "AND date_recorded BETWEEN %s AND %s "
                    "ORDER BY date_recorded",
                    (f"%{phrase}%", df, dt)
                )
                self._set_grid_cols(["Дата", "Продукт", "Комбинат", "Закупочная", "Отпускная"])
            elif idx == 1:
                dt = self.param_ctrls["date"].GetValue().strip()
                cur.execute(
                    "SELECT combine_name, product_name, purchase_price, sale_price "
                    "FROM v_prices_on_specific_date "
                    "WHERE date_recorded = %s "
                    "ORDER BY combine_name, product_name",
                    (dt,)
                )
                self._set_grid_cols(["Комбинат", "Продукт", "Закупочная", "Отпускная"])
            else:
                cur.execute(
                    "SELECT oblast, city, product_group, "
                    "avg_purchase_price, avg_sale_price "
                    "FROM v_avg_prices_by_region "
                    "ORDER BY oblast, city, product_group"
                )
                self._set_grid_cols(["Область", "Город", "Группа", "Ср. закупочная", "Ср. отпускная"])

            self._load_rows(cur.fetchall())
            cur.close(); conn.close()
        except Exception as ex:
            wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)


# ══════════════════════════════════════════════════════════════════════════════
#  ВКЛАДКА ПОЛЬЗОВАТЕЛЕЙ
# ══════════════════════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════════════
#  ДИАЛОГИ ПОЛЬЗОВАТЕЛЕЙ (с выпадающим списком ролей)
# ══════════════════════════════════════════════════════════════════════════════

ROLES = ["Администратор", "Аналитик", "Менеджер по закупкам"]


class UserAddDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title="Добавить пользователя", size=(460, 260))
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(4, 2, 10, 10)
        grid.AddGrowableCol(1)

        grid.Add(wx.StaticText(panel, label="Логин:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_login = wx.TextCtrl(panel, size=(300, 28))
        grid.Add(self.txt_login, 0, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="Пароль:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_pass = wx.TextCtrl(panel, size=(300, 28), style=wx.TE_PASSWORD)
        grid.Add(self.txt_pass, 0, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="ФИО:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_name = wx.TextCtrl(panel, size=(300, 28))
        grid.Add(self.txt_name, 0, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="Роль:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.cmb_role = wx.ComboBox(panel, choices=ROLES, style=wx.CB_READONLY, size=(300, 28))
        self.cmb_role.SetSelection(0)
        grid.Add(self.cmb_role, 0, wx.EXPAND)

        vbox.Add(grid, 0, wx.ALL, 14)
        btns = wx.StdDialogButtonSizer()
        btn_ok = wx.Button(panel, wx.ID_OK)
        btn_ok.SetDefault()
        btns.AddButton(btn_ok)
        btns.AddButton(wx.Button(panel, wx.ID_CANCEL))
        btns.Realize()
        vbox.Add(btns, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        panel.SetSizer(vbox)

    def get_login(self):    return self.txt_login.GetValue().strip()
    def get_password(self): return self.txt_pass.GetValue().strip()
    def get_name(self):     return self.txt_name.GetValue().strip()
    def get_role(self):     return self.cmb_role.GetValue()


class UserEditDialog(wx.Dialog):
    def __init__(self, parent, name="", role=""):
        super().__init__(parent, title="Изменить пользователя", size=(460, 200))
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(2, 2, 10, 10)
        grid.AddGrowableCol(1)

        grid.Add(wx.StaticText(panel, label="ФИО:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_name = wx.TextCtrl(panel, value=name, size=(300, 28))
        grid.Add(self.txt_name, 0, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="Роль:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.cmb_role = wx.ComboBox(panel, choices=ROLES, style=wx.CB_READONLY, size=(300, 28))
        if role in ROLES:
            self.cmb_role.SetSelection(ROLES.index(role))
        else:
            self.cmb_role.SetSelection(0)
        grid.Add(self.cmb_role, 0, wx.EXPAND)

        vbox.Add(grid, 0, wx.ALL, 14)
        btns = wx.StdDialogButtonSizer()
        btn_ok = wx.Button(panel, wx.ID_OK)
        btn_ok.SetDefault()
        btns.AddButton(btn_ok)
        btns.AddButton(wx.Button(panel, wx.ID_CANCEL))
        btns.Realize()
        vbox.Add(btns, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        panel.SetSizer(vbox)

    def get_name(self): return self.txt_name.GetValue().strip()
    def get_role(self): return self.cmb_role.GetValue()


class AboutDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title="О программе", size=(420, 260),
                         style=wx.DEFAULT_DIALOG_STYLE)
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        title_font = wx.Font(13, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL,
                             wx.FONTWEIGHT_BOLD)
        lbl_title = wx.StaticText(panel, label="Система учёта цен мясомолочного комбината")
        lbl_title.SetFont(title_font)
        lbl_title.Wrap(380)
        vbox.Add(lbl_title, 0, wx.ALL | wx.ALIGN_CENTER, 14)

        info = (
            "Авторы:\n"
            "  Аникиев Леонид Вячеславович\n"
            "  Бердников Константин Алексеевич\n\n"
            "Учебное заведение:\n"
            "  САФУ, ВШИТиАС\n\n"
            "Группа:  151415"
        )
        lbl_info = wx.StaticText(panel, label=info)
        lbl_info.Wrap(380)
        vbox.Add(lbl_info, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 14)

        line = wx.StaticLine(panel)
        vbox.Add(line, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 14)

        btn_ok = wx.Button(panel, wx.ID_OK, "Закрыть")
        btn_ok.SetDefault()
        vbox.Add(btn_ok, 0, wx.ALIGN_CENTER | wx.ALL, 10)
        panel.SetSizer(vbox)


class UsersTab(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.gp = GridPanel(self, [("ID", 40), ("Логин", 120), ("ФИО", 180), ("Роль", 160)])
        btn_box = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_add, self.btn_edit, self.btn_del = make_action_buttons(self)
        for b in (self.btn_add, self.btn_edit, self.btn_del):
            btn_box.Add(b, 0, wx.RIGHT, 4)
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(self.gp, 1, wx.EXPAND)
        vbox.Add(btn_box, 0, wx.ALL, 6)
        self.SetSizer(vbox)

        self.gp.btn_search.Bind(wx.EVT_BUTTON, self.on_search)
        self.btn_add.Bind(wx.EVT_BUTTON, self.on_add)
        self.btn_edit.Bind(wx.EVT_BUTTON, self.on_edit)
        self.btn_del.Bind(wx.EVT_BUTTON, self.on_del)
        self.btn_edit.Disable()
        self.btn_del.Disable()
        self.gp.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self._on_select)
        self.load()

    def load(self, phrase=""):
        conn = get_conn(); cur = conn.cursor()
        if phrase:
            cur.execute("SELECT id_user, login, full_name, role FROM users "
                        "WHERE full_name ILIKE %s ORDER BY id_user", (f"%{phrase}%",))
        else:
            cur.execute("SELECT id_user, login, full_name, role FROM users ORDER BY id_user")
        self.gp.load(cur.fetchall())
        cur.close(); conn.close()

    def _on_select(self, e):
        has = self.gp.get_selected_id() is not None
        self.btn_edit.Enable(has)
        self.btn_del.Enable(has)
        e.Skip()

    def on_search(self, e): self.load(self.gp.txt_search.GetValue().strip())

    def on_add(self, e):
        dlg = UserAddDialog(self)
        if dlg.ShowModal() == wx.ID_OK:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT add_user(%s,%s,%s,%s)",
                            (dlg.get_login(), dlg.get_password(),
                             dlg.get_name(), dlg.get_role()))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_edit(self, e):
        uid = self.gp.get_selected_id()
        if uid is None: return
        conn = get_conn(); cur = conn.cursor()
        cur.execute("SELECT full_name, role FROM users WHERE id_user=%s", (uid,))
        row = cur.fetchone(); cur.close(); conn.close()
        dlg = UserEditDialog(self, name=row[0], role=row[1])
        if dlg.ShowModal() == wx.ID_OK:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("UPDATE users SET full_name=%s, role=%s WHERE id_user=%s",
                            (dlg.get_name(), dlg.get_role(), uid))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)
        dlg.Destroy()

    def on_del(self, e):
        uid = self.gp.get_selected_id()
        if uid is None: return
        if wx.MessageBox(f"Удалить пользователя ID={uid}?", "Подтверждение",
                         wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            try:
                conn = get_conn(); cur = conn.cursor()
                cur.execute("SELECT delete_user(%s)", (uid,))
                conn.commit(); cur.close(); conn.close(); self.load()
            except Exception as ex: wx.MessageBox(str(ex), "Ошибка", wx.ICON_ERROR)


# ══════════════════════════════════════════════════════════════════════════════
#  ВКЛАДКА РЕЗЕРВНОГО КОПИРОВАНИЯ
# ══════════════════════════════════════════════════════════════════════════════

class BackupTab(wx.Panel):
    TABLES = ["region", "product", "combine", "price_history", "users"]

    def __init__(self, parent):
        super().__init__(parent)
        vbox = wx.BoxSizer(wx.VERTICAL)

        # ── Заголовок секции бекапа ──
        lbl_backup = wx.StaticText(self, label="Создание резервной копии")
        font_bold = lbl_backup.GetFont()
        font_bold.SetWeight(wx.FONTWEIGHT_BOLD)
        lbl_backup.SetFont(font_bold)
        vbox.Add(lbl_backup, 0, wx.ALL, 10)

        desc_backup = wx.StaticText(self,
            label="Экспортирует все таблицы базы данных в один JSON-файл на ваш выбор.")
        desc_backup.SetForegroundColour(wx.Colour(100, 100, 120))
        vbox.Add(desc_backup, 0, wx.LEFT | wx.BOTTOM, 10)

        self.btn_backup = wx.Button(self, label="💾  Создать резервную копию...", size=(260, 34))
        self.btn_backup.SetBackgroundColour(wx.Colour(220, 232, 255))
        self.btn_backup.SetForegroundColour(wx.Colour(30, 70, 180))
        vbox.Add(self.btn_backup, 0, wx.LEFT | wx.BOTTOM, 10)

        # ── Разделитель ──
        vbox.Add(wx.StaticLine(self), 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # ── Заголовок секции восстановления ──
        lbl_restore = wx.StaticText(self, label="Восстановление из резервной копии")
        lbl_restore.SetFont(font_bold)
        vbox.Add(lbl_restore, 0, wx.LEFT | wx.BOTTOM, 10)

        desc_restore = wx.StaticText(self,
            label="Загружает данные из JSON-файла. Существующие записи будут удалены и заменены. "
                  "Перед восстановлением будет запрошено подтверждение.")
        desc_restore.SetForegroundColour(wx.Colour(160, 60, 60))
        vbox.Add(desc_restore, 0, wx.LEFT | wx.BOTTOM, 10)

        self.btn_restore = wx.Button(self, label="📂  Восстановить из файла...", size=(260, 34))
        self.btn_restore.SetBackgroundColour(wx.Colour(255, 220, 220))
        self.btn_restore.SetForegroundColour(wx.Colour(180, 30, 30))
        vbox.Add(self.btn_restore, 0, wx.LEFT | wx.BOTTOM, 10)

        # ── Лог операций ──
        vbox.Add(wx.StaticLine(self), 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        lbl_log = wx.StaticText(self, label="Журнал операций")
        lbl_log.SetFont(font_bold)
        vbox.Add(lbl_log, 0, wx.LEFT | wx.BOTTOM, 10)

        self.txt_log = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.HSCROLL,
                                   size=(-1, 160))
        self.txt_log.SetBackgroundColour(wx.Colour(245, 245, 250))
        vbox.Add(self.txt_log, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self.SetSizer(vbox)
        self.btn_backup.Bind(wx.EVT_BUTTON, self.on_backup)
        self.btn_restore.Bind(wx.EVT_BUTTON, self.on_restore)

    def log(self, msg):
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        self.txt_log.AppendText(f"[{ts}] {msg}\n")

    def on_backup(self, e):
        import json, datetime
        default_name = f"backup_{datetime.date.today()}.json"
        dlg = wx.FileDialog(self, "Сохранить резервную копию",
                            wildcard="JSON файлы (*.json)|*.json",
                            defaultFile=default_name,
                            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy(); return
        path = dlg.GetPath()
        dlg.Destroy()

        self.log(f"Начало резервного копирования → {path}")
        try:
            conn = get_conn(); cur = conn.cursor()
            backup = {}
            for table in self.TABLES:
                cur.execute(f"SELECT * FROM {table}")
                cols = [d[0] for d in cur.description]
                rows = []
                for row in cur.fetchall():
                    rows.append({cols[i]: (str(v) if not isinstance(v, (int, float, str, type(None))) else v)
                                 for i, v in enumerate(row)})
                backup[table] = rows
                self.log(f"  {table}: {len(rows)} записей")
            cur.close(); conn.close()

            with open(path, "w", encoding="utf-8") as f:
                json.dump(backup, f, ensure_ascii=False, indent=2)

            self.log(f"Резервная копия успешно сохранена!")
            wx.MessageBox(f"Резервная копия создана:\n{path}", "Готово", wx.ICON_INFORMATION)
        except Exception as ex:
            self.log(f"ОШИБКА: {ex}")
            wx.MessageBox(str(ex), "Ошибка резервного копирования", wx.ICON_ERROR)

    def on_restore(self, e):
        import json
        dlg = wx.FileDialog(self, "Выбрать файл резервной копии",
                            wildcard="JSON файлы (*.json)|*.json",
                            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dlg.ShowModal() != wx.ID_OK:
            dlg.Destroy(); return
        path = dlg.GetPath()
        dlg.Destroy()

        confirm = wx.MessageBox(
            f"Восстановить данные из:\n{path}\n\n"
            "ВСЕ текущие данные будут удалены и заменены данными из файла.\n"
            "Это действие необратимо. Продолжить?",
            "Подтверждение восстановления",
            wx.YES_NO | wx.ICON_WARNING
        )
        if confirm != wx.YES:
            self.log("Восстановление отменено пользователем.")
            return

        self.log(f"Начало восстановления ← {path}")
        try:
            with open(path, "r", encoding="utf-8") as f:
                backup = json.load(f)

            conn = get_conn(); cur = conn.cursor()

            # Удаляем в обратном порядке (зависимости)
            for table in reversed(self.TABLES):
                if table in backup:
                    cur.execute(f"DELETE FROM {table}")
                    self.log(f"  {table}: очищена")

            # Вставляем в прямом порядке
            for table in self.TABLES:
                if table not in backup:
                    self.log(f"  {table}: отсутствует в файле, пропускаю")
                    continue
                rows = backup[table]
                if not rows:
                    continue
                cols = list(rows[0].keys())
                placeholders = ", ".join(["%s"] * len(cols))
                col_names = ", ".join(cols)
                inserted = 0
                for row in rows:
                    vals = [row[c] for c in cols]
                    cur.execute(f"INSERT INTO {table} ({col_names}) VALUES ({placeholders})", vals)
                    inserted += 1
                self.log(f"  {table}: восстановлено {inserted} записей")

            conn.commit(); cur.close(); conn.close()
            self.log("Восстановление завершено успешно!")
            wx.MessageBox("Данные успешно восстановлены из резервной копии.", "Готово", wx.ICON_INFORMATION)
        except Exception as ex:
            self.log(f"ОШИБКА: {ex}")
            wx.MessageBox(str(ex), "Ошибка восстановления", wx.ICON_ERROR)


# ══════════════════════════════════════════════════════════════════════════════
#  ГЛАВНЫЙ ФРЕЙМ
# ══════════════════════════════════════════════════════════════════════════════

class MainFrame(wx.Frame):
    def __init__(self, user):
        super().__init__(None, title=f"Мясомолочный комбинат  —  {user['name']} ({user['role']})",
                         size=(900, 620))
        self.user = user
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        self.nb = wx.Notebook(panel)

        # меню
        menubar = wx.MenuBar()
        help_menu = wx.Menu()
        item_about = help_menu.Append(wx.ID_ABOUT, "О программе")
        menubar.Append(help_menu, "Справка")
        self.SetMenuBar(menubar)
        self.Bind(wx.EVT_MENU, self.on_about, item_about)

        role = user["role"]
        is_manager = role in ("Менеджер по закупкам", "Администратор")
        is_analyst  = role in ("Аналитик", "Администратор")
        is_admin    = role == "Администратор"

        if is_manager:
            self.nb.AddPage(RegionsTab(self.nb),  "Регионы")
            self.nb.AddPage(ProductsTab(self.nb), "Продукты")
            self.nb.AddPage(CombinesTab(self.nb), "Комбинаты")
            self.nb.AddPage(PricesTab(self.nb),   "Цены")
        if is_analyst:
            self.nb.AddPage(AnalysisTab(self.nb), "Анализ цен")
        if is_admin:
            self.nb.AddPage(UsersTab(self.nb),    "Пользователи")
            self.nb.AddPage(BackupTab(self.nb),   "Резервные копии")

        def _refresh():
            w, h = self.GetSize()
            self.SetSize(w + 1, h)
            self.SetSize(w, h)
        wx.CallLater(100, lambda: _refresh() if self else None)

        vbox.Add(self.nb, 1, wx.EXPAND | wx.ALL, 4)
        panel.SetSizer(vbox)
        self.Centre()
        self.Show()

    def on_about(self, e):
        dlg = AboutDialog(self)
        dlg.ShowModal()
        dlg.Destroy()


# ══════════════════════════════════════════════════════════════════════════════
#  ТОЧКА ВХОДА
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys

    app = wx.App()
    # показываем диалог входа
    login_dlg = LoginDialog(None)
    if "--smoke-test" in sys.argv:
        # Проверяем работу цикла событий и закрываем окно без ручного ввода.
        def check_window():
            code = wx.ID_OK if login_dlg.IsShown() else wx.ID_CANCEL
            login_dlg.EndModal(code)

        wx.CallLater(300, check_window)
        result = login_dlg.ShowModal()
        login_dlg.Destroy()
        if result != wx.ID_OK:
            raise RuntimeError("Окно входа не открылось")
        print("Окно входа успешно открыто и закрыто.")
        sys.exit(0)

    if login_dlg.ShowModal() == wx.ID_OK:
        user = login_dlg.user
        login_dlg.Destroy()
        MainFrame(user)
        app.MainLoop()
    else:
        login_dlg.Destroy()
