SELECT *
FROM products;

SELECT name, quantity, min_quantity
FROM products
WHERE quantity < min_quantity;

SELECT name, quantity, price
FROM products
ORDER BY name ASC;

SELECT 
    categories.name AS category_name,
    COUNT(products.product_id) AS product_count
FROM products
JOIN categories ON products.category_id = categories.category_id
GROUP BY categories.name;

SELECT 
    name,
    quantity,
    price,
    quantity * price AS total_value
FROM products;

SELECT
    issues.issue_date,
    employees.full_name,
    departments.name AS department_name,
    products.name AS product_name,
    issues.quantity
FROM issues
JOIN employees ON issues.employee_id = employees.employee_id
JOIN departments ON employees.department_id = departments.department_id
JOIN products ON issues.product_id = products.product_id;

INSERT INTO products (name, category_id, unit, quantity, min_quantity, price)
VALUES ('Ластик', 2, 'шт.', 50, 10, 20.00);

UPDATE products
SET quantity = quantity + 20
WHERE product_id = 1;

DELETE FROM products
WHERE product_id = 11;

SELECT
    departments.name AS department_name,
    SUM(issues.quantity) AS total_issued
FROM issues
JOIN employees ON issues.employee_id = employees.employee_id
JOIN departments ON employees.department_id = departments.department_id
GROUP BY departments.name
ORDER BY total_issued DESC;