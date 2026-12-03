# Mini E-Commerce App

A lightweight, containerized 3-page mini e-commerce application built with Docker Compose, featuring a Product Catalog, Order History, and a Full CRUD Admin Panel.

## Tech Stack
- **Frontend:** HTML, Tailwind CSS, Vanilla JavaScript (served via Nginx Alpine)
- **Backend API:** Python FastAPI
- **Database:** PostgreSQL 16 Alpine
- **Monitoring Exporters:** Node Exporter & cAdvisor

## Important Note (API Requirement)
The frontend files (`index.html`, `orders.html`, `admin.html`) **will not display any data if opened directly as local files**. This application requires the **FastAPI Backend (`/api/...`)** and **PostgreSQL** services to be running for the catalog, checkout, and CRUD features to work.

## Pages & API Endpoints
**Frontend (Port `3000`):**
- `/` — Product Catalog & Checkout Simulation
- `/orders.html` — Order History fetched from PostgreSQL
- `/admin.html` — Admin Panel (Create, Read, Update, Delete Products)

**Backend API (Port `8000`):**
- `GET /api/products` — Retrieve all products
- `POST /api/products` — Create a new product
- `PUT /api/products/{id}` — Update an existing product
- `DELETE /api/products/{id}` — Delete a product
- `POST /api/checkout` — Process checkout & deduct stock
- `GET /api/orders` — Retrieve recent order history
- `GET /api/health` — API health check
- `GET /api/simulate-error` — Trigger a 500 error log for monitoring/alerting tests

## Quick Start
Make sure Docker and Docker Compose are installed, then run the following command inside the project directory:

```bash
docker compose up -d --build
