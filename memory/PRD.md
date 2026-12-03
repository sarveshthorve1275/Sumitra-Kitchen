# SUMITRA HOTEL — Product Requirements Document

## Original problem statement
Build a complete, low-budget, responsive Maharashtrian cloud-kitchen ordering website for SUMITRA HOTEL in Karjat, Maharashtra. The MVP must connect a customer website and secure admin dashboard to the same MongoDB database, support COD ordering and status tracking, and prioritize essential functionality, security, cultural visual design, and low implementation cost.

## Architecture decisions
- Frontend: React with React Router, lightweight reusable components, localStorage only for temporary cart persistence.
- Backend: existing FastAPI infrastructure reused instead of rebuilding the project with Express, as explicitly allowed by the brief.
- Database: MongoDB through the existing `MONGO_URL`; menu, orders, and authorized user-role records are persistent.
- Authentication: Emergent-managed Clerk email/password identity with server-verified sessions; app roles remain in MongoDB and every admin API enforces the admin role.
- Payments: Cash on Delivery only; no payment gateway or unnecessary external integration.
- Images: optimized external food photography URLs; no generated image workload.

## User personas
- Customer: browses the menu, filters dishes, manages a cart, places COD orders, and tracks status.
- Super Admin / Kitchen Owner: reviews business statistics, manages dishes and availability, processes orders, and controls admin access.
- Kitchen Team Member: may create an account but cannot access protected administration until promoted by an admin.

## Core requirements (static)
- Premium saffron, cream, charcoal, and earthy Maharashtrian identity with Marathi messaging.
- Twelve editable dishes with images, descriptions, pricing, category, food type, and availability.
- Search, category filtering, Veg/Non-Veg filtering, responsive cart, quantity controls, and server-calculated totals.
- COD checkout with customer validation, unique order number, confirmation, and secure status lookup by order number plus mobile.
- Admin dashboard with real MongoDB totals, revenue, active orders, menu management, status updates, and access management.
- Anonymous and non-admin users must be denied protected APIs and dashboard features.
- Responsive customer and admin interfaces for mobile, tablet, and desktop.

## What's been implemented
### 2026-12-03 — Complete MVP
- Built the branded homepage, full menu, About, contact/footer, testimonials, fresh-food feature band, cart, checkout, confirmation, and tracking pages.
- Seeded 12 Maharashtrian dishes with unique dish-appropriate photography and editable prices/content.
- Implemented persistent MongoDB menu and order APIs, server-authoritative totals, input validation, status history fields, indexes, and error handling.
- Implemented secure email/password sign-in, first-admin assignment for `sarveshthorve1275@gmail.com`, protected admin APIs, role checks, environment isolation, and an access-management page.
- Built dashboard statistics, order management, menu CRUD, price and availability controls, and responsive admin navigation.
- Verified public ordering, persistence, filtering, mobile layouts, invalid-input handling, quantity limits, route scrolling, anonymous API denial, and production compilation.

## Prioritized backlog
### P0 — Required before normal use
- None.

### P1 — Owner setup and content polish
- First owner sign-up with the approved email to create a private password and activate Super Admin access.
- Replace the editable sample phone number and operating hours with final business details if they differ.
- Review and adjust sample dish prices before accepting customer orders.

### P2 — Optional later enhancements
- Upload original SUMITRA HOTEL dish photography for a more distinctive brand presentation.
- Add configurable delivery zones and delivery fees if service expands outside the current free-delivery area.
- Add printable kitchen order tickets if daily order volume grows.

## Next tasks
1. Owner creates the first account using `sarveshthorve1275@gmail.com` on the secure sign-up page.
2. Confirm final menu pricing, availability, phone number, and hours in the admin dashboard/content.
3. Process one real internal trial order from checkout through Delivered status.
