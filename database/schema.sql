-- ShopMate AI schema (MySQL 8.0.16+). All money is in INR.
-- Statements are separated by semicolons; do not put semicolons inside comments or strings.

CREATE TABLE IF NOT EXISTS categories (
    id          INT PRIMARY KEY,
    name        VARCHAR(80)  NOT NULL UNIQUE,
    description VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS brands (
    id   INT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS products (
    id           INT PRIMARY KEY,
    sku          VARCHAR(32)   NOT NULL UNIQUE,
    name         VARCHAR(160)  NOT NULL,
    category_id  INT           NOT NULL,
    brand_id     INT           NOT NULL,
    description  TEXT          NOT NULL,
    features     JSON          NOT NULL,
    price        DECIMAL(10,2) NOT NULL,
    mrp          DECIMAL(10,2) NOT NULL,
    -- Cached from reviews by the loader. NULL means "not rated", never 0.
    avg_rating   DECIMAL(3,2)  NULL,
    review_count INT           NOT NULL DEFAULT 0,
    image_url    VARCHAR(255)  NULL,
    is_active    BOOLEAN       NOT NULL DEFAULT TRUE,
    FOREIGN KEY (category_id) REFERENCES categories(id),
    FOREIGN KEY (brand_id)    REFERENCES brands(id),
    CHECK (price > 0 AND mrp >= price),
    CHECK (avg_rating IS NULL OR avg_rating BETWEEN 1 AND 5),
    INDEX idx_products_category_price (category_id, price),
    INDEX idx_products_brand (brand_id),
    INDEX idx_products_rating (avg_rating),
    FULLTEXT INDEX ft_products_text (name, description)
);

-- One row per attribute. value_num allows exact numeric filters (ram_gb >= 16).
CREATE TABLE IF NOT EXISTS product_specifications (
    product_id INT           NOT NULL,
    spec_key   VARCHAR(50)   NOT NULL,
    value_text VARCHAR(120)  NOT NULL,
    value_num  DECIMAL(12,2) NULL,
    unit       VARCHAR(20)   NULL,
    PRIMARY KEY (product_id, spec_key),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    INDEX idx_spec_num (spec_key, value_num),
    INDEX idx_spec_text (spec_key, value_text)
);

CREATE TABLE IF NOT EXISTS reviews (
    id            INT PRIMARY KEY,
    product_id    INT          NOT NULL,
    reviewer_name VARCHAR(80)  NOT NULL,
    rating        TINYINT      NOT NULL,
    title         VARCHAR(120) NOT NULL,
    body          TEXT         NOT NULL,
    verified      BOOLEAN      NOT NULL,
    created_at    DATE         NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CHECK (rating BETWEEN 1 AND 5),
    INDEX idx_reviews_product (product_id)
);

CREATE TABLE IF NOT EXISTS inventory (
    product_id INT         NOT NULL,
    warehouse  VARCHAR(40) NOT NULL,
    quantity   INT         NOT NULL,
    reserved   INT         NOT NULL DEFAULT 0,
    updated_at TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (product_id, warehouse),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CHECK (quantity >= 0 AND reserved >= 0 AND reserved <= quantity)
);

CREATE TABLE IF NOT EXISTS users (
    id           INT PRIMARY KEY,
    display_name VARCHAR(80) NOT NULL
);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id    INT          NOT NULL,
    pref_key   VARCHAR(50)  NOT NULL,
    pref_value VARCHAR(120) NOT NULL,
    PRIMARY KEY (user_id, pref_key),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Single source of truth for stock. A product with no inventory row counts as 0.
CREATE OR REPLACE VIEW v_product_stock AS
SELECT p.id AS product_id,
       CAST(COALESCE(SUM(i.quantity - i.reserved), 0) AS SIGNED) AS available_qty
FROM products p
LEFT JOIN inventory i ON i.product_id = p.id
GROUP BY p.id;
