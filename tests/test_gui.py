"""Проверки окон wxPython. Подключение идёт к временной базе."""
import os
import unittest
from unittest.mock import patch

import wx
import gui
from database import test_connection


class TestGUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = wx.App()

    def setUp(self):
        guard = patch.object(gui, "get_conn", test_connection)
        guard.start()
        self.addCleanup(guard.stop)
        messages = patch.object(wx, "MessageBox", return_value=wx.OK)
        self.message = messages.start()
        self.addCleanup(messages.stop)

    def open_frame(self, role):
        frame = gui.MainFrame({"name": "Тест", "role": role})
        self.addCleanup(frame.Destroy)
        self.app.Yield()
        self.assertTrue(frame.IsShown())
        self.message.assert_not_called()
        return frame.nb

    def test_login_rejected(self):
        """Неправильный пароль не открывает главное окно."""
        dlg = gui.LoginDialog(None)
        self.addCleanup(dlg.Destroy)
        dlg.txt_login.SetValue("demo")
        dlg.txt_pass.SetValue("wrong")
        dlg.on_login(None)
        self.assertIsNone(dlg.user)
        self.assertEqual(self.message.call_args.args[0], "Неверный логин или пароль.")

    def test_login_and_main_window(self):
        """Реальный вход в приложение и проверка всех семи вкладок."""
        dlg = gui.LoginDialog(None)
        self.addCleanup(dlg.Destroy)
        dlg.txt_login.SetValue("demo")
        dlg.txt_pass.SetValue(os.environ["DEMO_PASSWORD"])

        def login():
            try:
                dlg.on_login(None)
            finally:
                if dlg.user is None and dlg.IsModal():
                    dlg.EndModal(wx.ID_CANCEL)

        wx.CallAfter(login)
        result = dlg.ShowModal()
        self.message.assert_not_called()
        self.assertEqual(result, wx.ID_OK)
        self.assertEqual(dlg.user["role"], "Администратор")
        frame = gui.MainFrame(dlg.user)
        self.addCleanup(frame.Destroy)
        self.app.Yield()
        self.assertTrue(frame.IsShown())
        nb = frame.nb
        self.assertEqual([nb.GetPageText(i) for i in range(nb.GetPageCount())],
                         ["Регионы", "Продукты", "Комбинаты", "Цены", "Анализ цен",
                          "Пользователи", "Резервные копии"])
        self.assertEqual(nb.GetPage(3).gp.grid.GetNumberRows(), 3)
        self.message.assert_not_called()

    def test_manager_search(self):
        """У менеджера четыре вкладки, поиск оставляет нужный товар."""
        nb = self.open_frame("Менеджер по закупкам")
        self.assertEqual(nb.GetPageCount(), 4)
        products = nb.GetPage(1)
        products.gp.txt_search.SetValue("молок")
        products.on_search(None)
        self.assertEqual(products.gp.grid.GetNumberRows(), 1)
        self.assertEqual(products.gp.grid.GetCellValue(0, 1), "Молоко")

    def test_analyst_report(self):
        """Аналитику доступен только анализ. Среднее вычисляется в PostgreSQL."""
        nb = self.open_frame("Аналитик")
        self.assertEqual(nb.GetPageCount(), 1)
        self.assertEqual(nb.GetPageText(0), "Анализ цен")
        report = nb.GetPage(0)
        report.choice.SetSelection(2)
        report.on_choice(None)
        report.on_run(None)
        self.message.assert_not_called()
        self.assertEqual(report.grid.GetNumberRows(), 2)
        rows = {report.grid.GetCellValue(i, 2): report.grid.GetCellValue(i, 3)
                for i in range(2)}
        self.assertEqual(rows, {"Мясо": "320.00", "Молочная продукция": "55.00"})
