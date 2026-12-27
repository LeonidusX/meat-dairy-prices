-- Мясомолочный комбинат — полный скрипт инициализации БД

CREATE SCHEMA IF NOT EXISTS anikiev_l;
SET search_path TO anikiev_l;

-- ТАБЛИЦЫ

CREATE TABLE IF NOT EXISTS region (
    id_region SERIAL PRIMARY KEY,
    city      VARCHAR(100) NOT NULL,
    oblast    VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS product (
    id_product    SERIAL PRIMARY KEY,
    name          VARCHAR(150) NOT NULL,
    grade         VARCHAR(50),
    product_group VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS combine (
    id_combine       SERIAL PRIMARY KEY,
    name             VARCHAR(200) NOT NULL,
    address          VARCHAR(255) NOT NULL,
    phone            VARCHAR(20),
    contact_name     VARCHAR(150),
    contact_position VARCHAR(100),
    id_region        INT REFERENCES region(id_region) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS price_history (
    id_price       SERIAL PRIMARY KEY,
    id_product     INT NOT NULL REFERENCES product(id_product) ON DELETE CASCADE,
    id_combine     INT NOT NULL REFERENCES combine(id_combine) ON DELETE CASCADE,
    date_recorded DATE NOT NULL DEFAULT CURRENT_DATE,
    purchase_price NUMERIC(10,2) NOT NULL CHECK (purchase_price > 0),
    sale_price     NUMERIC(10,2) NOT NULL CHECK (sale_price > 0),
    UNIQUE (id_product, id_combine, date_recorded)
);

CREATE TABLE IF NOT EXISTS users (
    id_user        SERIAL PRIMARY KEY,
    login          VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name      VARCHAR(150) NOT NULL,
    role           VARCHAR(50) NOT NULL DEFAULT 'Аналитик'
         CHECK (role IN ('Администратор','Аналитик','Менеджер по закупкам'))
);

CREATE TABLE IF NOT EXISTS audit_log (
    id_audit    SERIAL PRIMARY KEY,
    table_name VARCHAR(100) NOT NULL,
    action_type VARCHAR(20) NOT NULL CHECK (action_type IN
('INSERT','UPDATE','DELETE')),




     user_name   VARCHAR(100),
     action_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
     old_data    JSONB,
     new_data    JSONB
);

-- ФУНКЦИИ — РЕГИОНЫ

CREATE OR REPLACE FUNCTION add_region(p_city VARCHAR, p_oblast VARCHAR)
RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
     INSERT INTO region(city, oblast) VALUES (p_city, p_oblast) RETURNING id_region INTO
v_id;
     RETURN v_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION update_region(p_id INT, p_city VARCHAR, p_oblast VARCHAR)
RETURNS BOOLEAN AS $$
BEGIN
     UPDATE region SET city=p_city, oblast=p_oblast WHERE id_region=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION delete_region(p_id INT)
RETURNS BOOLEAN AS $$
BEGIN
     DELETE FROM region WHERE id_region=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION search_regions(p_phrase TEXT)
RETURNS TABLE(id_region INT, city VARCHAR, oblast VARCHAR) AS $$
BEGIN
     RETURN QUERY
         SELECT r.id_region, r.city, r.oblast FROM region r
         WHERE r.city ILIKE '%' || p_phrase || '%'
            OR r.oblast ILIKE '%' || p_phrase || '%'
         ORDER BY r.id_region;
END;
$$ LANGUAGE plpgsql;

-- ФУНКЦИИ — ПРОДУКТЫ

CREATE OR REPLACE FUNCTION add_product(p_name VARCHAR, p_grade VARCHAR, p_group VARCHAR)
RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
     INSERT INTO product(name, grade, product_group) VALUES (p_name, p_grade, p_group)
     RETURNING id_product INTO v_id;
     RETURN v_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION update_product(p_id INT, p_name VARCHAR, p_grade VARCHAR,
p_group VARCHAR)
RETURNS BOOLEAN AS $$
BEGIN
    UPDATE product SET name=p_name, grade=p_grade, product_group=p_group WHERE
id_product=p_id;
    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION delete_product(p_id INT)
RETURNS BOOLEAN AS $$
BEGIN
     DELETE FROM product WHERE id_product=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION search_products(p_phrase TEXT)
RETURNS TABLE(id_product INT, name VARCHAR, grade VARCHAR, product_group VARCHAR) AS $$
BEGIN
     RETURN QUERY
         SELECT p.id_product, p.name, p.grade, p.product_group FROM product p
         WHERE p.name ILIKE '%' || p_phrase || '%'
         ORDER BY p.id_product;
END;
$$ LANGUAGE plpgsql;

-- ФУНКЦИИ — КОМБИНАТЫ

CREATE OR REPLACE FUNCTION add_combine(
     p_name VARCHAR, p_address VARCHAR, p_phone VARCHAR,
     p_contact VARCHAR, p_position VARCHAR, p_region_id INT)
RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
     INSERT INTO combine(name, address, phone, contact_name, contact_position, id_region)
     VALUES (p_name, p_address, p_phone, p_contact, p_position, p_region_id)
     RETURNING id_combine INTO v_id;
     RETURN v_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION update_combine(
     p_id INT, p_name VARCHAR, p_address VARCHAR, p_phone VARCHAR,
     p_contact VARCHAR, p_position VARCHAR, p_region_id INT)
RETURNS BOOLEAN AS $$
BEGIN
     UPDATE combine SET name=p_name, address=p_address, phone=p_phone,
         contact_name=p_contact, contact_position=p_position, id_region=p_region_id
     WHERE id_combine=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION delete_combine(p_id INT)
RETURNS BOOLEAN AS $$
BEGIN
     DELETE FROM combine WHERE id_combine=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION get_combine_full_info(p_id INT)
RETURNS TEXT AS $$
DECLARE v_result TEXT;
BEGIN
    SELECT name || ', ' || contact_name || ' (' || contact_position || '), тел: ' ||
phone
    INTO v_result FROM combine WHERE id_combine=p_id;
    RETURN v_result;
END;
$$ LANGUAGE plpgsql;

-- ФУНКЦИИ — ЦЕНЫ

CREATE OR REPLACE FUNCTION add_price(
     p_prod_id INT, p_comb_id INT, p_date DATE,
     p_purchase NUMERIC, p_sale NUMERIC)
RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
     INSERT INTO price_history(id_product, id_combine, date_recorded, purchase_price,
sale_price)
     VALUES (p_prod_id, p_comb_id, COALESCE(p_date, CURRENT_DATE), p_purchase, p_sale)
     RETURNING id_price INTO v_id;
     RETURN v_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION update_price(p_id INT, p_purchase NUMERIC, p_sale NUMERIC)
RETURNS BOOLEAN AS $$
BEGIN
     UPDATE price_history SET purchase_price=p_purchase, sale_price=p_sale WHERE
id_price=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION delete_price(p_id INT)
RETURNS BOOLEAN AS $$
BEGIN
     DELETE FROM price_history WHERE id_price=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- ФУНКЦИИ — ПОЛЬЗОВАТЕЛИ

CREATE OR REPLACE FUNCTION add_user(
     p_login VARCHAR, p_hash VARCHAR, p_name VARCHAR, p_role VARCHAR)
RETURNS INT AS $$
DECLARE v_id INT;
BEGIN
     INSERT INTO users(login, password_hash, full_name, role)
     VALUES (p_login, p_hash, p_name, p_role)
     RETURNING id_user INTO v_id;
     RETURN v_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION delete_user(p_id INT)
RETURNS BOOLEAN AS $$
BEGIN
     DELETE FROM users WHERE id_user=p_id;
     RETURN FOUND;
END;
$$ LANGUAGE plpgsql;

-- ФУНКЦИИ — АНАЛИТИКА

CREATE OR REPLACE FUNCTION get_price_statistics(p_column TEXT)
RETURNS TEXT AS $$
DECLARE
     v_min NUMERIC; v_max NUMERIC; v_avg NUMERIC;
BEGIN
     EXECUTE format(
         'SELECT MIN(%I), MAX(%I), AVG(%I) FROM price_history',
         p_column, p_column, p_column
     ) INTO v_min, v_max, v_avg;
     RETURN format('MIN=%s, MAX=%s, AVG=%s',
                   ROUND(v_min, 2), ROUND(v_max, 2), ROUND(v_avg, 2));
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION get_product_group_share(p_group VARCHAR)
RETURNS NUMERIC AS $$
DECLARE v_total INT; v_count INT;
BEGIN
     SELECT COUNT(*) INTO v_total FROM product;
     SELECT COUNT(*) INTO v_count FROM product WHERE product_group = p_group;
     IF v_total = 0 THEN RETURN 0; END IF;
     RETURN ROUND(v_count::NUMERIC / v_total * 100, 2);
END;
$$ LANGUAGE plpgsql;

-- ТРИГГЕРЫ

CREATE OR REPLACE FUNCTION trg_fn_before_insert_price()
RETURNS TRIGGER AS $$
BEGIN
     IF NEW.purchase_price <= 0 THEN
         RAISE EXCEPTION 'Закупочная цена должна быть больше 0';
    END IF;
     IF NEW.sale_price < NEW.purchase_price THEN
         RAISE EXCEPTION 'Отпускная цена не может быть меньше закупочной';
    END IF;
     IF NEW.date_recorded IS NULL THEN
         NEW.date_recorded := CURRENT_DATE;
     END IF;
     RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_before_insert_price ON price_history;
CREATE TRIGGER trg_before_insert_price
    BEFORE INSERT ON price_history
    FOR EACH ROW EXECUTE FUNCTION trg_fn_before_insert_price();

CREATE OR REPLACE FUNCTION trg_fn_before_update_price()
RETURNS TRIGGER AS $$
BEGIN
     IF NEW.id_product <> OLD.id_product OR NEW.id_combine <> OLD.id_combine THEN
         RAISE EXCEPTION 'Изменение привязки продукта или комбината запрещено';
    END IF;
     IF NEW.purchase_price <= 0 THEN
         RAISE EXCEPTION 'Закупочная цена должна быть больше 0';
    END IF;
     IF NEW.sale_price < NEW.purchase_price THEN
         RAISE EXCEPTION 'Отпускная цена не может быть меньше закупочной';
    END IF;
     RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_before_update_price ON price_history;
CREATE TRIGGER trg_before_update_price
    BEFORE UPDATE ON price_history
    FOR EACH ROW EXECUTE FUNCTION trg_fn_before_update_price();

CREATE OR REPLACE FUNCTION trg_fn_audit_price_history()
RETURNS TRIGGER AS $$
BEGIN
     INSERT INTO audit_log(table_name, action_type, user_name, old_data, new_data)
     VALUES (
         'price_history', TG_OP, current_user,
         CASE WHEN TG_OP = 'INSERT' THEN NULL ELSE to_jsonb(OLD) - 'password_hash' END,
         CASE WHEN TG_OP = 'DELETE' THEN NULL ELSE to_jsonb(NEW) - 'password_hash' END
     );
     RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_price_history ON price_history;
CREATE TRIGGER trg_audit_price_history
    AFTER INSERT OR UPDATE OR DELETE ON price_history
    FOR EACH ROW EXECUTE FUNCTION trg_fn_audit_price_history();

CREATE OR REPLACE FUNCTION trg_fn_audit_generic()
RETURNS TRIGGER AS $$
BEGIN
     INSERT INTO audit_log(table_name, action_type, user_name, old_data, new_data)
     VALUES (
         TG_TABLE_NAME, TG_OP, current_user,
         CASE WHEN TG_OP = 'INSERT' THEN NULL ELSE to_jsonb(OLD) - 'password_hash' END,
         CASE WHEN TG_OP = 'DELETE' THEN NULL ELSE to_jsonb(NEW) - 'password_hash' END
     );
     RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_region ON region;
DROP TRIGGER IF EXISTS trg_audit_product ON product;
DROP TRIGGER IF EXISTS trg_audit_combine ON combine;
DROP TRIGGER IF EXISTS trg_audit_users   ON users;

CREATE TRIGGER trg_audit_region AFTER INSERT OR UPDATE OR DELETE ON region FOR EACH ROW
EXECUTE FUNCTION trg_fn_audit_generic();
CREATE TRIGGER trg_audit_product AFTER INSERT OR UPDATE OR DELETE ON product FOR EACH ROW
EXECUTE FUNCTION trg_fn_audit_generic();
CREATE TRIGGER trg_audit_combine AFTER INSERT OR UPDATE OR DELETE ON combine FOR EACH ROW
EXECUTE FUNCTION trg_fn_audit_generic();
CREATE TRIGGER trg_audit_users   AFTER INSERT OR UPDATE OR DELETE ON users   FOR EACH ROW
EXECUTE FUNCTION trg_fn_audit_generic();

-- ПРЕДСТАВЛЕНИЯ

CREATE OR REPLACE VIEW v_expensive_purchases AS
    SELECT * FROM price_history WHERE purchase_price > 300;

CREATE OR REPLACE VIEW v_price_dynamics AS
    SELECT pr.name AS product_name, pr.product_group,
           co.name AS combine_name,
           ph.date_recorded, ph.purchase_price, ph.sale_price
    FROM price_history ph
    JOIN product pr ON ph.id_product = pr.id_product
    JOIN combine co ON ph.id_combine = co.id_combine;

CREATE OR REPLACE VIEW v_prices_on_specific_date AS
    SELECT co.name AS combine_name, pr.name AS product_name,
           ph.purchase_price, ph.sale_price, ph.date_recorded
    FROM price_history ph
    JOIN combine co ON ph.id_combine = co.id_combine
    JOIN product pr ON ph.id_product = pr.id_product;

CREATE OR REPLACE VIEW v_avg_prices_by_region AS
    SELECT r.city, r.oblast, pr.product_group,
           ROUND(AVG(ph.purchase_price), 2) AS avg_purchase_price,
           ROUND(AVG(ph.sale_price), 2)     AS avg_sale_price
    FROM price_history ph
    JOIN product pr ON ph.id_product = pr.id_product
    JOIN combine co ON ph.id_combine = co.id_combine
    JOIN region r ON co.id_region = r.id_region
    GROUP BY r.city, r.oblast, pr.product_group;

CREATE OR REPLACE VIEW v_aggregated_product_stats AS
    SELECT product_group,
           COUNT(*)                AS total,
           AVG(purchase_price)     AS avg_purchase,
           MAX(sale_price)         AS max_sale,
           MIN(purchase_price)     AS min_purchase
    FROM price_history ph
    JOIN product p USING(id_product)
    GROUP BY product_group;

CREATE OR REPLACE VIEW v_sorted_combines AS
    SELECT * FROM combine ORDER BY name ASC;

CREATE OR REPLACE VIEW v_distinct_product_groups AS
    SELECT DISTINCT product_group FROM product;

CREATE OR REPLACE VIEW v_outer_join_products_prices AS
    SELECT p.id_product, p.name, p.product_group,
           ph.date_recorded, ph.purchase_price, ph.sale_price
    FROM product p
    LEFT JOIN price_history ph ON p.id_product = ph.id_product;

CREATE OR REPLACE VIEW v_regions_without_combines AS
    SELECT id_region, city, oblast FROM region
    EXCEPT
    SELECT r.id_region, r.city, r.oblast FROM region r JOIN combine c USING(id_region);

CREATE OR REPLACE VIEW v_all_cities AS
    SELECT city FROM region
    UNION
    SELECT split_part(address, ',', 1) FROM combine;

CREATE OR REPLACE VIEW v_products_above_avg_max_price AS
    SELECT * FROM product
    WHERE id_product IN (
        SELECT id_product FROM price_history
        GROUP BY id_product
        HAVING MAX(sale_price) > (SELECT AVG(sale_price) FROM price_history)
    );
