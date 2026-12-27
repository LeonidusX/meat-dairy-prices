-- Только для пустой тестовой БД.
SET search_path TO anikiev_l;
INSERT INTO region(city, oblast) VALUES ('Архангельск', 'Архангельская область');
INSERT INTO product(name, grade, product_group) VALUES
    ('Говядина', 'I', 'Мясо'), ('Молоко', 'Высший', 'Молочная продукция');
INSERT INTO combine(name, address, id_region) VALUES
    ('Учебный комбинат', 'Архангельск, ул. Учебная, 1', 1);
SELECT add_price(1, 1, '2026-04-01', 310, 395);
SELECT add_price(1, 1, '2026-05-01', 330, 405);
SELECT add_price(2, 1, '2026-04-01', 55, 70);
