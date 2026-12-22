# Data Model

Core entities supporting TrolleyLogic's price database, smart shopping lists, family coordination, receipts, and rewards.

## Product
- `id`: Unique canonical product identifier
- `brand`: Brand name (e.g. `Spekko`, `Tastic`, `Allsome`)
- `name`: Normalised product name
- `category`: Product category (e.g. `rice`, `dairy`, `pantry`)
- `size`: Canonical pack size label (e.g. `10kg`, `2L`)
- `base_quantity` / `base_unit`: Numeric base size for unit-price math (`10000`, `g`)
- `nutrition`: Optional nutritional metadata

## StorePrice
- `product_id`: Foreign key to `Product`
- `store`: Store chain (`Shoprite`, `Checkers`, `Pick n Pay`, `Spar`, etc.)
- `suburb` / `city`: Optional location availability
- `price`: Regular price (ZAR)
- `promo_price`: Optional discounted/combo price (ZAR)
- `source`: `scraper` | `flyer` | `manual` | `receipt` (**receipts override scraped data**)
- `updated_at`: ISO-8601 timestamp

## ShoppingList
- `id`: List identifier
- `owner_id`: User ID
- `parent_list_id`: Optional parent ID for split-store sublists
- `status`: `OPEN` | `CLOSED`
- `strategy`: `single_store` | `split_store`
- `assigned_member_ids`: Consenting family members assigned to this list/sublist
- `items`: List of `{product_id, quantity, estimated_price, actual_price, status}`
- `totals`: `{estimated_total, actual_total, savings}`

## Receipt Update Rule
When a user confirms an extracted receipt:
1. Update the **attached list** (actual prices, discounts, totals, mark purchased).
2. Update all currently **`OPEN` lists** containing matching products.
3. Update the **product database** so new/duplicated lists use the latest prices.
4. **Never update `CLOSED` lists** — they are locked historical records.
