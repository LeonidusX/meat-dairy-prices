"""Интеграционные тесты функций, представлений и триггеров PostgreSQL."""
import unittest
import psycopg2

from database import test_connection as get_conn


class BaseDBTestCase(unittest.TestCase):
    """Базовый класс: каждый тест выполняется в отдельной
    транзакции, которая откатывается в tearDown, чтобы
    тесты не изменяли постоянные данные таблиц."""

    def setUp(self):
        self.conn = get_conn()
        self.cur = self.conn.cursor()

    def tearDown(self):
        self.conn.rollback()
        self.cur.close()
        self.conn.close()


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ ФУНКЦИЙ — РЕГИОНЫ
# ════════════════════════════════════════════════════════════════

class TestRegionFunctions(BaseDBTestCase):
    """Тестирование функций add_region, update_region,
    delete_region, search_regions."""

    def test_add_region_returns_new_id(self):
        """add_region должна вернуть положительный идентификатор
        новой записи и фактически создать запись в таблице region."""
        self.cur.execute("SELECT add_region(%s, %s)", ("Тестоград", "Тестовая область"))
        new_id = self.cur.fetchone()[0]
        self.assertIsNotNone(new_id)
        self.assertGreater(new_id, 0)

        self.cur.execute("SELECT city, oblast FROM region WHERE id_region=%s", (new_id,))
        row = self.cur.fetchone()
        self.assertEqual(row, ("Тестоград", "Тестовая область"))

    def test_update_region_changes_values(self):
        """update_region должна изменить город и область
        существующей записи и вернуть TRUE."""
        self.cur.execute("SELECT add_region(%s, %s)", ("Старый Город", "Старая область"))
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT update_region(%s, %s, %s)",
                         (new_id, "Новый Город", "Новая область"))
        result = self.cur.fetchone()[0]
        self.assertTrue(result)

        self.cur.execute("SELECT city, oblast FROM region WHERE id_region=%s", (new_id,))
        row = self.cur.fetchone()
        self.assertEqual(row, ("Новый Город", "Новая область"))

    def test_update_region_nonexistent_returns_false(self):
        """update_region для несуществующего id должна вернуть FALSE."""
        self.cur.execute("SELECT update_region(%s, %s, %s)", (999999, "X", "Y"))
        result = self.cur.fetchone()[0]
        self.assertFalse(result)

    def test_delete_region_removes_row(self):
        """delete_region должна удалить запись и вернуть TRUE."""
        self.cur.execute("SELECT add_region(%s, %s)", ("Удаляемый Город", "Область"))
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_region(%s)", (new_id,))
        result = self.cur.fetchone()[0]
        self.assertTrue(result)

        self.cur.execute("SELECT * FROM region WHERE id_region=%s", (new_id,))
        self.assertIsNone(self.cur.fetchone())

    def test_search_regions_finds_by_city(self):
        """search_regions должна находить регион по части
        названия города без учёта регистра."""
        self.cur.execute("SELECT add_region(%s, %s)", ("Архангельск", "Архангельская область"))

        self.cur.execute("SELECT * FROM search_regions(%s)", ("архан",))
        rows = self.cur.fetchall()
        cities = [r[1] for r in rows]
        self.assertIn("Архангельск", cities)

    def test_search_regions_no_match_returns_empty(self):
        """search_regions для несуществующей подстроки
        должна вернуть пустой результат."""
        self.cur.execute("SELECT * FROM search_regions(%s)", ("несуществующий_город_zzz",))
        rows = self.cur.fetchall()
        self.assertEqual(rows, [])


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ ФУНКЦИЙ — ПРОДУКЦИЯ
# ════════════════════════════════════════════════════════════════

class TestProductFunctions(BaseDBTestCase):
    """Тестирование функций add_product, update_product,
    delete_product, search_products."""

    def test_add_product_returns_new_id(self):
        self.cur.execute("SELECT add_product(%s, %s, %s)",
                         ("Тестовый сыр", "Высший", "Сыры"))
        new_id = self.cur.fetchone()[0]
        self.assertGreater(new_id, 0)

        self.cur.execute("SELECT name, grade, product_group FROM product WHERE id_product=%s",
                         (new_id,))
        row = self.cur.fetchone()
        self.assertEqual(row, ("Тестовый сыр", "Высший", "Сыры"))

    def test_add_product_without_grade(self):
        """grade допускает NULL — продукт должен быть
        добавлен без указания сорта."""
        self.cur.execute("SELECT add_product(%s, %s, %s)",
                         ("Тестовый продукт без сорта", None, "Прочее"))
        new_id = self.cur.fetchone()[0]
        self.assertGreater(new_id, 0)

        self.cur.execute("SELECT grade FROM product WHERE id_product=%s", (new_id,))
        self.assertIsNone(self.cur.fetchone()[0])

    def test_update_product(self):
        self.cur.execute("SELECT add_product(%s, %s, %s)", ("Старое имя", "Первый", "Мясо"))
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT update_product(%s, %s, %s, %s)",
                         (new_id, "Новое имя", "Высший", "Мясо"))
        self.assertTrue(self.cur.fetchone()[0])

        self.cur.execute("SELECT name, grade FROM product WHERE id_product=%s", (new_id,))
        self.assertEqual(self.cur.fetchone(), ("Новое имя", "Высший"))

    def test_delete_product(self):
        self.cur.execute("SELECT add_product(%s, %s, %s)", ("Удаляемый продукт", "Первый", "Мясо"))
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_product(%s)", (new_id,))
        self.assertTrue(self.cur.fetchone()[0])

        self.cur.execute("SELECT * FROM product WHERE id_product=%s", (new_id,))
        self.assertIsNone(self.cur.fetchone())

    def test_search_products_finds_by_name(self):
        """search_products должна находить продукт
        по части названия (например, исходные тестовые
        данные содержат продукт 'Молоко')."""
        self.cur.execute("SELECT * FROM search_products(%s)", ("молок",))
        rows = self.cur.fetchall()
        names = [r[1] for r in rows]
        self.assertTrue(any("Молоко" in n for n in names))


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ ФУНКЦИЙ — КОМБИНАТЫ
# ════════════════════════════════════════════════════════════════

class TestCombineFunctions(BaseDBTestCase):
    """Тестирование функций add_combine, update_combine,
    delete_combine, get_combine_full_info."""

    def _get_existing_region_id(self):
        self.cur.execute("SELECT id_region FROM region ORDER BY id_region LIMIT 1")
        return self.cur.fetchone()[0]

    def test_add_combine_with_region(self):
        region_id = self._get_existing_region_id()
        self.cur.execute(
            "SELECT add_combine(%s,%s,%s,%s,%s,%s)",
            ("Тестовый комбинат", "г. Тест, ул. Тестовая, 1",
             "+7(000)000-00-00", "Тестов Тест Тестович", "Директор", region_id)
        )
        new_id = self.cur.fetchone()[0]
        self.assertGreater(new_id, 0)

        self.cur.execute("SELECT name, id_region FROM combine WHERE id_combine=%s", (new_id,))
        row = self.cur.fetchone()
        self.assertEqual(row, ("Тестовый комбинат", region_id))

    def test_add_combine_without_region(self):
        """id_region может быть NULL — комбинат может
        существовать без указания региона."""
        self.cur.execute(
            "SELECT add_combine(%s,%s,%s,%s,%s,%s)",
            ("Комбинат без региона", "Адрес неизвестен", None, None, None, None)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT id_region FROM combine WHERE id_combine=%s", (new_id,))
        self.assertIsNone(self.cur.fetchone()[0])

    def test_update_combine(self):
        region_id = self._get_existing_region_id()
        self.cur.execute(
            "SELECT add_combine(%s,%s,%s,%s,%s,%s)",
            ("Имя до изменения", "Адрес", "+7(111)111-11-11", "Иванов", "Менеджер", region_id)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute(
            "SELECT update_combine(%s,%s,%s,%s,%s,%s,%s)",
            (new_id, "Имя после изменения", "Новый адрес", "+7(222)222-22-22",
             "Петров", "Директор", region_id)
        )
        self.assertTrue(self.cur.fetchone()[0])

        self.cur.execute("SELECT name, contact_name FROM combine WHERE id_combine=%s", (new_id,))
        self.assertEqual(self.cur.fetchone(), ("Имя после изменения", "Петров"))

    def test_delete_combine(self):
        self.cur.execute(
            "SELECT add_combine(%s,%s,%s,%s,%s,%s)",
            ("Удаляемый комбинат", "Адрес", None, None, None, None)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_combine(%s)", (new_id,))
        self.assertTrue(self.cur.fetchone()[0])

        self.cur.execute("SELECT * FROM combine WHERE id_combine=%s", (new_id,))
        self.assertIsNone(self.cur.fetchone())

    def test_get_combine_full_info_format(self):
        """get_combine_full_info должна вернуть строку,
        содержащую название, ФИО и должность контактного лица."""
        self.cur.execute(
            "SELECT add_combine(%s,%s,%s,%s,%s,%s)",
            ("Информационный комбинат", "Адрес", "+7(333)333-33-33",
             "Сидоров Пётр", "Начальник склада", None)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT get_combine_full_info(%s)", (new_id,))
        info = self.cur.fetchone()[0]
        self.assertIn("Информационный комбинат", info)
        self.assertIn("Сидоров Пётр", info)
        self.assertIn("Начальник склада", info)
        self.assertIn("+7(333)333-33-33", info)


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ ФУНКЦИЙ И ТРИГГЕРОВ — ИСТОРИЯ ЦЕН
# ════════════════════════════════════════════════════════════════

class TestPriceFunctionsAndTriggers(BaseDBTestCase):
    """Тестирование функций add_price, update_price,
    delete_price и триггеров проверки цен."""

    def _get_existing_product_id(self):
        self.cur.execute("SELECT id_product FROM product ORDER BY id_product LIMIT 1")
        return self.cur.fetchone()[0]

    def _get_existing_combine_id(self):
        self.cur.execute("SELECT id_combine FROM combine ORDER BY id_combine LIMIT 1")
        return self.cur.fetchone()[0]

    def test_add_price_valid(self):
        """Корректная запись цены (закупочная > 0,
        отпускная >= закупочной) должна успешно добавиться."""
        pid = self._get_existing_product_id()
        cid = self._get_existing_combine_id()

        self.cur.execute(
            "SELECT add_price(%s,%s,%s,%s,%s)",
            (pid, cid, "2030-01-01", 100.00, 150.00)
        )
        new_id = self.cur.fetchone()[0]
        self.assertGreater(new_id, 0)

    def test_add_price_with_null_date_uses_current_date(self):
        """При передаче NULL вместо даты триггер должен
        подставить текущую дату (CURRENT_DATE)."""
        pid = self._get_existing_product_id()
        cid = self._get_existing_combine_id()

        # дата должна быть уникальной для пары (продукт, комбинат),
        # поэтому для надёжности теста добавляем ещё один продукт
        self.cur.execute("SELECT add_product(%s,%s,%s)", ("Продукт для теста даты", "Первый", "Тест"))
        pid_new = self.cur.fetchone()[0]

        self.cur.execute(
            "SELECT add_price(%s,%s,%s,%s,%s)",
            (pid_new, cid, None, 50.00, 60.00)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT date_recorded FROM price_history WHERE id_price=%s", (new_id,))
        date_recorded = self.cur.fetchone()[0]
        self.cur.execute("SELECT CURRENT_DATE")
        self.assertEqual(date_recorded, self.cur.fetchone()[0])

    def test_add_price_negative_purchase_raises(self):
        """Триггер trg_before_insert_price должен запретить
        добавление записи с закупочной ценой <= 0."""
        pid = self._get_existing_product_id()
        cid = self._get_existing_combine_id()

        with self.assertRaises(psycopg2.errors.RaiseException):
            self.cur.execute(
                "SELECT add_price(%s,%s,%s,%s,%s)",
                (pid, cid, "2030-02-01", 0, 100.00)
            )

    def test_add_price_sale_below_purchase_raises(self):
        """Триггер должен запретить добавление записи,
        в которой отпускная цена меньше закупочной."""
        pid = self._get_existing_product_id()
        cid = self._get_existing_combine_id()

        with self.assertRaises(psycopg2.errors.RaiseException):
            self.cur.execute(
                "SELECT add_price(%s,%s,%s,%s,%s)",
                (pid, cid, "2030-03-01", 200.00, 100.00)
            )

    def test_update_price_valid(self):
        pid = self._get_existing_product_id()
        cid = self._get_existing_combine_id()

        self.cur.execute(
            "SELECT add_price(%s,%s,%s,%s,%s)",
            (pid, cid, "2030-04-01", 100.00, 150.00)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT update_price(%s,%s,%s)", (new_id, 110.00, 160.00))
        self.assertTrue(self.cur.fetchone()[0])

        self.cur.execute("SELECT purchase_price, sale_price FROM price_history WHERE id_price=%s",
                         (new_id,))
        purchase, sale = self.cur.fetchone()
        self.assertEqual(float(purchase), 110.00)
        self.assertEqual(float(sale), 160.00)

    def test_update_price_sale_below_purchase_raises(self):
        """Триггер trg_before_update_price должен запретить
        обновление, в результате которого отпускная цена
        становится меньше закупочной."""
        pid = self._get_existing_product_id()
        cid = self._get_existing_combine_id()

        self.cur.execute(
            "SELECT add_price(%s,%s,%s,%s,%s)",
            (pid, cid, "2030-05-01", 100.00, 150.00)
        )
        new_id = self.cur.fetchone()[0]

        with self.assertRaises(psycopg2.errors.RaiseException):
            self.cur.execute("SELECT update_price(%s,%s,%s)", (new_id, 200.00, 100.00))

    def test_delete_price(self):
        pid = self._get_existing_product_id()
        cid = self._get_existing_combine_id()

        self.cur.execute(
            "SELECT add_price(%s,%s,%s,%s,%s)",
            (pid, cid, "2030-06-01", 100.00, 150.00)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_price(%s)", (new_id,))
        self.assertTrue(self.cur.fetchone()[0])

        self.cur.execute("SELECT * FROM price_history WHERE id_price=%s", (new_id,))
        self.assertIsNone(self.cur.fetchone())


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ ФУНКЦИЙ — ПОЛЬЗОВАТЕЛИ
# ════════════════════════════════════════════════════════════════

class TestUserFunctions(BaseDBTestCase):
    """Тестирование функций add_user, delete_user
    и ограничения CHECK на поле role."""

    def test_add_user_valid_role(self):
        self.cur.execute(
            "SELECT add_user(%s,%s,%s,%s)",
            ("test_user_1", "test_pass", "Тестов Тест Тестович", "Аналитик")
        )
        new_id = self.cur.fetchone()[0]
        self.assertGreater(new_id, 0)

        self.cur.execute("SELECT login, role FROM users WHERE id_user=%s", (new_id,))
        self.assertEqual(self.cur.fetchone(), ("test_user_1", "Аналитик"))

    def test_add_user_invalid_role_raises(self):
        """Ограничение CHECK на поле role должно запретить
        добавление пользователя с недопустимой ролью."""
        with self.assertRaises(psycopg2.errors.CheckViolation):
            self.cur.execute(
                "SELECT add_user(%s,%s,%s,%s)",
                ("test_user_bad_role", "pass", "Тестов Тест", "Несуществующая роль")
            )

    def test_add_user_duplicate_login_raises(self):
        """Ограничение UNIQUE на поле login должно запретить
        добавление пользователя с уже существующим логином."""
        self.cur.execute(
            "SELECT add_user(%s,%s,%s,%s)",
            ("test_user_dup", "pass1", "Первый Пользователь", "Аналитик")
        )
        self.cur.fetchone()

        with self.assertRaises(psycopg2.errors.UniqueViolation):
            self.cur.execute(
                "SELECT add_user(%s,%s,%s,%s)",
                ("test_user_dup", "pass2", "Второй Пользователь", "Аналитик")
            )

    def test_delete_user(self):
        self.cur.execute(
            "SELECT add_user(%s,%s,%s,%s)",
            ("test_user_delete", "pass", "Удаляемый Пользователь", "Аналитик")
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_user(%s)", (new_id,))
        self.assertTrue(self.cur.fetchone()[0])

        self.cur.execute("SELECT * FROM users WHERE id_user=%s", (new_id,))
        self.assertIsNone(self.cur.fetchone())


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ ПРЕДСТАВЛЕНИЙ (АНАЛИТИКА)
# ════════════════════════════════════════════════════════════════

class TestAnalyticalViews(BaseDBTestCase):
    """Тестирование представлений v_price_dynamics,
    v_prices_on_specific_date, v_avg_prices_by_region."""

    def test_v_price_dynamics_returns_data_for_existing_product(self):
        """Представление динамики цен должно возвращать записи
        для товара 'Говядина' (присутствует в тестовых данных)."""
        self.cur.execute(
            "SELECT date_recorded, product_name, combine_name, "
            "purchase_price, sale_price "
            "FROM v_price_dynamics "
            "WHERE product_name ILIKE %s "
            "AND date_recorded BETWEEN %s AND %s "
            "ORDER BY date_recorded",
            ("%Говядина%", "2026-01-01", "2026-12-31")
        )
        rows = self.cur.fetchall()
        self.assertGreater(len(rows), 0)
        for row in rows:
            self.assertIn("Говядина", row[1])

    def test_v_price_dynamics_purchase_le_sale(self):
        """Для всех строк представления динамики цен
        закупочная цена не должна превышать отпускную
        (гарантируется триггером)."""
        self.cur.execute(
            "SELECT purchase_price, sale_price FROM v_price_dynamics"
        )
        rows = self.cur.fetchall()
        self.assertGreater(len(rows), 0)
        for purchase, sale in rows:
            self.assertLessEqual(float(purchase), float(sale))

    def test_v_prices_on_specific_date(self):
        """Представление цен на дату должно возвращать записи
        для известной даты тестовых данных (2026-04-01)."""
        self.cur.execute(
            "SELECT combine_name, product_name, purchase_price, sale_price "
            "FROM v_prices_on_specific_date "
            "WHERE date_recorded = %s "
            "ORDER BY combine_name, product_name",
            ("2026-04-01",)
        )
        rows = self.cur.fetchall()
        self.assertGreater(len(rows), 0)

    def test_v_prices_on_specific_date_empty_for_far_future(self):
        """Для даты, по которой данных нет, представление
        должно вернуть пустой результат."""
        self.cur.execute(
            "SELECT * FROM v_prices_on_specific_date WHERE date_recorded = %s",
            ("2099-12-31",)
        )
        rows = self.cur.fetchall()
        self.assertEqual(rows, [])

    def test_v_avg_prices_by_region_structure(self):
        """Представление средних цен по регионам должно
        содержать столбцы oblast, city, product_group и
        агрегированные средние значения, причём средняя
        отпускная цена не меньше средней закупочной."""
        self.cur.execute(
            "SELECT oblast, city, product_group, "
            "avg_purchase_price, avg_sale_price "
            "FROM v_avg_prices_by_region "
            "ORDER BY oblast, city, product_group"
        )
        rows = self.cur.fetchall()
        self.assertGreater(len(rows), 0)
        for oblast, city, group, avg_purchase, avg_sale in rows:
            self.assertIsNotNone(oblast)
            self.assertIsNotNone(city)
            self.assertIsNotNone(group)
            self.assertLessEqual(float(avg_purchase), float(avg_sale))


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ АУДИТА (ТРИГГЕРЫ ЖУРНАЛИРОВАНИЯ)
# ════════════════════════════════════════════════════════════════

class TestAuditTriggers(BaseDBTestCase):
    """Тестирование триггеров аудита (audit_log)
    для таблиц region, product, combine, users, price_history."""

    def test_insert_region_creates_audit_record(self):
        """Добавление записи в region должно создать
        соответствующую запись в audit_log с action_type='INSERT'."""
        self.cur.execute("SELECT add_region(%s, %s)", ("Аудит Город", "Аудит Область"))
        new_id = self.cur.fetchone()[0]

        self.cur.execute(
            "SELECT action_type, new_data FROM audit_log "
            "WHERE table_name=%s AND action_type='INSERT' "
            "ORDER BY id_audit DESC LIMIT 1",
            ("region",)
        )
        row = self.cur.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "INSERT")
        self.assertEqual(row[1]["id_region"], new_id)

    def test_update_product_creates_audit_record_with_old_and_new_data(self):
        """Обновление записи в product должно создать запись
        в audit_log с action_type='UPDATE', содержащую
        старые и новые значения."""
        self.cur.execute("SELECT add_product(%s,%s,%s)", ("Аудит продукт", "Первый", "Тест"))
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT update_product(%s,%s,%s,%s)",
                         (new_id, "Аудит продукт изменён", "Высший", "Тест"))
        self.cur.fetchone()

        self.cur.execute(
            "SELECT old_data, new_data FROM audit_log "
            "WHERE table_name=%s AND action_type='UPDATE' "
            "ORDER BY id_audit DESC LIMIT 1",
            ("product",)
        )
        old_data, new_data = self.cur.fetchone()
        self.assertEqual(old_data["name"], "Аудит продукт")
        self.assertEqual(new_data["name"], "Аудит продукт изменён")

    def test_delete_combine_creates_audit_record(self):
        """Удаление записи из combine должно создать запись
        в audit_log с action_type='DELETE'."""
        self.cur.execute(
            "SELECT add_combine(%s,%s,%s,%s,%s,%s)",
            ("Аудит комбинат", "Адрес", None, None, None, None)
        )
        new_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_combine(%s)", (new_id,))
        self.cur.fetchone()

        self.cur.execute(
            "SELECT old_data FROM audit_log "
            "WHERE table_name=%s AND action_type='DELETE' "
            "ORDER BY id_audit DESC LIMIT 1",
            ("combine",)
        )
        old_data = self.cur.fetchone()[0]
        self.assertEqual(old_data["id_combine"], new_id)


# ════════════════════════════════════════════════════════════════
#  ТЕСТЫ ЦЕЛОСТНОСТИ ДАННЫХ (ВНЕШНИЕ КЛЮЧИ)
# ════════════════════════════════════════════════════════════════

class TestReferentialIntegrity(BaseDBTestCase):
    """Тестирование поведения внешних ключей при удалении
    связанных записей (ON DELETE SET NULL / CASCADE)."""

    def test_delete_region_sets_combine_region_to_null(self):
        """При удалении региона у связанных комбинатов
        поле id_region должно устанавливаться в NULL
        (ON DELETE SET NULL), а не приводить к ошибке
        или удалению комбината."""
        self.cur.execute("SELECT add_region(%s,%s)", ("Временный регион", "Временная область"))
        region_id = self.cur.fetchone()[0]

        self.cur.execute(
            "SELECT add_combine(%s,%s,%s,%s,%s,%s)",
            ("Комбинат временного региона", "Адрес", None, None, None, region_id)
        )
        combine_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_region(%s)", (region_id,))
        self.cur.fetchone()

        self.cur.execute("SELECT id_region FROM combine WHERE id_combine=%s", (combine_id,))
        self.assertIsNone(self.cur.fetchone()[0])

    def test_delete_product_cascades_to_price_history(self):
        """При удалении продукта связанные записи
        price_history должны быть автоматически удалены
        (ON DELETE CASCADE)."""
        self.cur.execute("SELECT add_product(%s,%s,%s)", ("Каскадный продукт", "Первый", "Тест"))
        product_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT id_combine FROM combine ORDER BY id_combine LIMIT 1")
        combine_id = self.cur.fetchone()[0]

        self.cur.execute(
            "SELECT add_price(%s,%s,%s,%s,%s)",
            (product_id, combine_id, "2030-07-01", 10.00, 20.00)
        )
        price_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT delete_product(%s)", (product_id,))
        self.cur.fetchone()

        self.cur.execute("SELECT * FROM price_history WHERE id_price=%s", (price_id,))
        self.assertIsNone(self.cur.fetchone())

    def test_unique_price_constraint(self):
        """Повторное добавление записи цены для той же пары
        (продукт, комбинат) на ту же дату должно быть
        запрещено ограничением UNIQUE."""
        self.cur.execute("SELECT add_product(%s,%s,%s)", ("Уникальный продукт", "Первый", "Тест"))
        product_id = self.cur.fetchone()[0]

        self.cur.execute("SELECT id_combine FROM combine ORDER BY id_combine LIMIT 1")
        combine_id = self.cur.fetchone()[0]

        self.cur.execute(
            "SELECT add_price(%s,%s,%s,%s,%s)",
            (product_id, combine_id, "2030-08-01", 10.00, 20.00)
        )
        self.cur.fetchone()

        with self.assertRaises(psycopg2.errors.UniqueViolation):
            self.cur.execute(
                "SELECT add_price(%s,%s,%s,%s,%s)",
                (product_id, combine_id, "2030-08-01", 15.00, 25.00)
            )


if __name__ == "__main__":
    unittest.main()
