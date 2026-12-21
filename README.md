# Bugatti Store

## 1. Project Overview

**Bugatti Store** is a web-based e-commerce application developed using Python Flask and MySQL. The website provides an online platform for browsing Bugatti cars, spare parts, and accessories.

Customers can create accounts, browse products, add items to their shopping cart, apply promo codes, place orders, and track their previous purchases.

The system also includes an Admin Dashboard for managing products, inventory, suppliers, promotional codes, and sales reports.

## 2. Project Objectives

- Develop a functional e-commerce website.
- Provide an easy-to-use shopping experience.
- Manage products and inventory efficiently.
- Store customer and order information in a MySQL database.
- Support secure user authentication.
- Provide administrative tools for store management.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Flask | Web application framework |
| MySQL | Database management system |
| HTML5 | Web page structure |
| CSS3 | Website styling |
| JavaScript | Interactive website functionality |
| Jinja2 | Dynamic HTML templates |
| MySQL Connector | Python-MySQL connection |
| Werkzeug | Password hashing and security |

## 4. Main Features

### Customer Features
- User registration and login.
- Customer profile management.
- Browse available products.
- Search and filter products by category and type.
- View product details and prices.
- Add products to the shopping cart.
- Update or remove cart items.
- Apply promotional discount codes.
- Complete the checkout process.
- Select a payment method.
- View previous orders.

### Admin Features
- Admin authentication.
- Admin dashboard with store statistics.
- Add and edit products.
- Manage product categories and suppliers.
- Monitor available stock.
- Create supplier orders.
- Confirm received supplier orders.
- Manage promotional codes.
- View sales reports.
- Monitor top customers and best-selling products.

## 5. Database Structure

The project uses a MySQL database named:

`bugatti_store`

The database includes the following main tables:

- `users`
- `categories`
- `suppliers`
- `products`
- `cart_items`
- `promo_codes`
- `orders`
- `order_items`
- `supplier_orders`
- `supplier_order_items`

The database also includes additional SQL features:

- Stored Procedures
- Triggers
- Views

The checkout process uses the stored procedure `sp_checkout`.

## 6. Project Requirements

Before running the project, make sure the following software is installed:

- Python 3.10 or newer.
- MySQL Server.
- MySQL Workbench (recommended).
- Visual Studio Code or another code editor.

## 7. Installation and Setup

### Step 1: Install Python Dependencies

Open the project folder in the terminal and run:

```bash
pip install -r requirements.txt
```

### Step 2: Set Up the Database

1. Open MySQL Workbench.
2. Connect to your MySQL Server.
3. Open `database_DDL.sql`.
4. Execute the DDL file to create the database and its structure.
5. Open `database_DML.sql`.
6. Execute the DML file to insert the initial data.

**Important:** The DDL script contains a database deletion and recreation command. Running it again will delete the existing project database and its data.

### Step 3: Configure Database Connection

Configure the MySQL connection in `app.py` using your local database settings.

For security, database credentials and the Flask secret key should be stored in environment variables instead of being published directly in the source code.

### Step 4: Run the Application

Start the Flask application:

```bash
python app.py
```

### Step 5: Open the Website

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## 8. Project Structure

```text
Bugatti-Store/
│
├── app.py
├── requirements.txt
├── database_DDL.sql
├── database_DML.sql
│
├── templates/
│   ├── welcome.html
│   ├── login.html
│   ├── register.html
│   ├── profile.html
│   ├── shop.html
│   ├── cart.html
│   ├── orders.html
│   ├── admin_home.html
│   ├── admin_products.html
│   ├── admin_stock.html
│   ├── admin_promos.html
│   └── admin_reports.html
│
└── static/
    ├── css/
    ├── js/
    └── images/
```

*Note: The structure above shows the main project files and templates. Additional template and static files may exist.*

## 9. Security

- Passwords are stored using password hashing.
- Login sessions are used to manage authenticated users.
- Admin and customer routes have role-based access control.
- SQL queries use parameterized inputs.
- Database credentials should not be shared publicly.

## 10. Conclusion

The Bugatti Store project demonstrates how Python Flask and MySQL can be integrated to build a functional e-commerce website.

It provides customer shopping features and administrative management tools in one application, including product management, inventory control, order processing, and sales reporting.

---

**Project Name:** Bugatti Store  
**Project Type:** E-Commerce Web Application  
**Backend:** Python Flask  
**Database:** MySQL
