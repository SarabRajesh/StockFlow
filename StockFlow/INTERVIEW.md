# StockFlow interview preparation

Use these notes to understand the project, reproduce the workflows, and customize the source code. Only describe work you personally completed or understand; this is a generated starter application.

## 30-second explanation
StockFlow is an inventory and order management application designed for small businesses. It maintains product details, tracks available stock and records customer orders. When an order is created, the backend checks stock availability and updates the inventory automatically. A dashboard shows stock alerts and sales summaries. The application uses Python, FastAPI, SQLite and basic web technologies.

## Common questions
1. **Why SQLite?** It is a lightweight relational database stored in a local file, ideal for a small demonstration without setting up a separate database server.
2. **What is CRUD?** Create, Read, Update and Delete. These operations are implemented for product records.
3. **What is a primary key and a foreign key?** The product id uniquely identifies a product. The product_id in the orders table references that product.
4. **What happens if stock is insufficient?** The order is rejected and neither stock nor order records are changed.
5. **What is a transaction?** A group of database changes that succeeds or fails as a unit. Stock deduction and order insertion occur in one transaction.
6. **What is a REST API?** A way for the frontend to communicate with backend endpoints using HTTP methods such as GET, POST, PUT and DELETE.
7. **How do you prevent duplicate products?** Each SKU has a unique database constraint. A duplicate SKU is rejected.
8. **How is low stock identified?** Compare current stock with the product's reorder level; a value at or below the threshold creates an alert.
9. **How is SQL injection reduced?** Queries use parameter placeholders rather than concatenating user input into SQL commands.
10. **How did you test it?** Run the automated suite covering valid operations and invalid inputs, then manually add products, place orders and restock in the browser. Explain which tests you actually ran yourself.
11. **How are prices calculated?** Store rupees as integer paise, multiply by quantity for totals and convert back to rupees for display.
12. **What would you improve?** Add user authentication, role-based permissions, multiple order items and cancellation workflows.

## Resume entry (after personally running, understanding and adapting the project)
**StockFlow — Inventory & Order Management System**
Tech Stack: Python, FastAPI, SQL, SQLite, HTML5, CSS3, JavaScript
- Developed a web application to manage product records, stock levels and customer orders.
- Implemented CRUD operations, SQL-based data storage and automatic stock updates with low-stock alerts.
- Added input validation, sales summaries and CSV exports; tested valid and invalid inventory workflows.

## Make the project your own
Run the demo, change the product categories and dashboard styling, add a feature such as order search, write a test for it, and commit your work to GitHub. Be ready to explain the relevant functions and SQL queries rather than memorizing the description.
