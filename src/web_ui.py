from bottle import Bottle, run, template, request, redirect
import os
import inventory
import sales
import logger
import db_manager

app = Bottle()

# ==== HTML TEMPLATES ====
HTML_BASE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Phone Shop Inventory</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f0f2f5; color: #333; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        nav { background: #2c3e50; padding: 0 20px; display: flex; gap: 15px; align-items: center; height: 50px; }
        nav a { color: white; text-decoration: none; padding: 15px 10px; font-weight: 500; transition: background 0.2s; }
        nav a:hover { background: #34495e; }
        nav .logo { flex: 1; font-size: 1.2em; font-weight: bold; }
        .card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1, h2 { color: #2c3e50; margin-bottom: 15px; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #34495e; color: white; font-weight: 600; }
        tr:hover { background: #f9f9f9; }
        .btn { padding: 10px 18px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 14px; text-decoration: none; display: inline-block; transition: background 0.2s; }
        .btn:hover { background: #2980b9; }
        .btn-success { background: #27ae60; }
        .btn-success:hover { background: #229954; }
        .btn-danger { background: #e74c3c; }
        .btn-danger:hover { background: #c0392b; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; font-weight: 600; }
        input, select, textarea { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px; }
        input:focus, select:focus, textarea:focus { outline: none; border-color: #3498db; }
        .alert { padding: 12px; border-radius: 4px; margin-bottom: 15px; font-weight: 500; }
        .alert-success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .alert-error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px; }
        .stat-card { background: #3498db; color: white; padding: 20px; border-radius: 8px; text-align: center; }
        .stat-card h3 { font-size: 2em; margin-bottom: 5px; }
        .actions { margin-bottom: 20px; }
        .badge { padding: 4px 8px; border-radius: 3px; font-size: 0.85em; font-weight: 600; }
        .badge-low { background: #e74c3c; color: white; }
        .badge-ok { background: #27ae60; color: white; }
        @media (max-width: 768px) { .container { padding: 10px; } th, td { padding: 8px; font-size: 0.9em; } }
    </style>
</head>
<body>
    <nav>
        <div class="logo">📱 Phone Repair Shop</div>
        <a href="/">Dashboard</a>
        <a href="/inventory">Inventory</a>
        <a href="/sales">Sales</a>
        <a href="/logs">Logs</a>
        <a href="/shutdown" class="btn-danger" style="margin-left: auto;">Lock & Exit</a>
    </nav>
    <div class="container">
        {{! content }}
    </div>
</body>
</html>
"""

HTML_INDEX = template(HTML_BASE, content="""
<h1>Dashboard</h1>
<div class="stats">
    <div class="stat-card">
        <h3>{{total_items}}</h3>
        <p>Total Items</p>
    </div>
    <div class="stat-card" style="background: #e74c3c;">
        <h3>{{low_stock}}</h3>
        <p>Low Stock Items</p>
    </div>
    <div class="stat-card" style="background: #27ae60;">
        <h3>{{recent_sales}}</h3>
        <p>Recent Sales</p>
    </div>
</div>
<div class="card">
    <h2>Quick Actions</h2>
    <div class="actions">
        <a href="/add" class="btn btn-success">➕ Add Item</a>
        <a href="/sale" class="btn btn-success">💰 Record Sale</a>
        <a href="/stock" class="btn">🔄 Update Stock</a>
    </div>
</div>
<div class="card">
    <h2>Low Stock Alerts</h2>
    % if low_stock_items:
    <table>
        <tr><th>ID</th><th>Name</th><th>Current Stock</th></tr>
        % for item in low_stock_items:
        <tr><td>{{item[0]}}</td><td>{{item[1]}}</td><td><span class="badge badge-low">{{item[2]}}</span></td></tr>
        % end
    </table>
    % else:
    <p>✅ All stock levels are healthy!</p>
    % end
</div>
""")

HTML_INVENTORY = template(HTML_BASE, content="""
<h1>Inventory</h1>
<div class="actions">
    <a href="/add" class="btn btn-success">➕ Add New Item</a>
</div>
<div class="card">
    <table>
        <tr><th>ID</th><th>Name</th><th>Category</th><th>Qty</th><th>Buy Price</th><th>Sell Price</th><th>Description</th><th>Actions</th></tr>
        % for item in items:
            <tr>
                <td>{{item[0]}}</td>
                <td>{{item[1]}}</td>
                <td>{{item[2]}}</td>
                <td>
                    % if item[3] < 5:
                        <span class="badge badge-low">{{item[3]}}</span>
                    % else:
                        <span class="badge badge-ok">{{item[3]}}</span>
                    % end
                </td>
                <td>${{"%.2f" % (item[4] or 0)}}</td>
                <td>${{"%.2f" % (item[5] or 0)}}</td>
                <td>{{item[6] or 'N/A'}}</td>
                <td>
                    <a href="/edit/{{item[0]}}" class="btn">Edit</a>
                </td>
            </tr>
        % end
    </table>
</div>
""")

HTML_ADD_ITEM = template(HTML_BASE, content="""
<h1>Add New Item</h1>
<div class="card">
    <form method="POST" action="/add">
        <div class="form-group">
            <label>Name *</label>
            <input type="text" name="name" required>
        </div>
        <div class="form-group">
            <label>Category *</label>
            <select name="category" required>
                <option value="phone">Phone</option>
                <option value="panel">Panel</option>
                <option value="accessory">Accessory</option>
                <option value="other">Other</option>
            </select>
        </div>
        <div class="form-group">
            <label>Initial Stock *</label>
            <input type="number" name="stock" required>
        </div>
        <div class="form-group">
            <label>Purchase Price ($) *</label>
            <input type="number" step="0.01" name="buy_price" required>
        </div>
        <div class="form-group">
            <label>Selling Price ($) *</label>
            <input type="number" step="0.01" name="sell_price" required>
        </div>
        <div class="form-group">
            <label>Description</label>
            <textarea name="description"></textarea>
        </div>
        <button type="submit" class="btn btn-success">Save Item</button>
        <a href="/inventory" class="btn">Cancel</a>
    </form>
</div>
""")

HTML_UPDATE_STOCK = template(HTML_BASE, content="""
<h1>Update Stock</h1>
<div class="card">
    <form method="POST" action="/stock">
        <div class="form-group">
            <label>Item ID *</label>
            <input type="number" name="item_id" required>
        </div>
        <div class="form-group">
            <label>Quantity Change (+/-) *</label>
            <input type="number" name="change" required placeholder="10 or -5">
        </div>
        <div class="form-group">
            <label>Notes (reason)</label>
            <input type="text" name="notes" placeholder="e.g., New shipment, damaged">
        </div>
        <button type="submit" class="btn">Update Stock</button>
        <a href="/inventory" class="btn">Cancel</a>
    </form>
</div>
""")

HTML_RECORD_SALE = template(HTML_BASE, content="""
<h1>Record Sale</h1>
<div class="card">
    <form method="POST" action="/sale">
        <div class="form-group">
            <label>Item ID *</label>
            <input type="number" name="item_id" required>
        </div>
        <div class="form-group">
            <label>Quantity Sold *</label>
            <input type="number" name="quantity" required min="1">
        </div>
        <div class="form-group">
            <label>Sale Price per Unit ($) *</label>
            <input type="number" step="0.01" name="price" required>
        </div>
        <div class="form-group">
            <label>Notes (optional)</label>
            <input type="text" name="notes" placeholder="e.g., Cash, Customer name">
        </div>
        <button type="submit" class="btn btn-success">Record Sale</button>
        <a href="/inventory" class="btn">Cancel</a>
    </form>
</div>
""")

HTML_SALES_HISTORY = template(HTML_BASE, content="""
<h1>Sales History</h1>
<div class="card">
    <table>
        <tr><th>ID</th><th>Item</th><th>Qty</th><th>Unit Price</th><th>Total</th><th>Date/Time</th><th>Notes</th></tr>
        % for sale in sales:
            <tr>
                <td>{{sale[0]}}</td>
                <td>{{sale[1]}}</td>
                <td>{{sale[2]}}</td>
                <td>${{"%.2f" % sale[3]}}</td>
                <td>${{"%.2f" % (sale[2] * sale[3])}}</td>
                <td>{{sale[4]}}</td>
                <td>{{sale[5] or 'N/A'}}</td>
            </tr>
        % end
    </table>
</div>
""")

HTML_LOGS = template(HTML_BASE, content="""
<h1>Action Logs</h1>
<div class="card">
    <table>
        <tr><th>ID</th><th>Action</th><th>Timestamp</th><th>Details</th></tr>
        % for log in logs:
            <tr>
                <td>{{log[0]}}</td>
                <td>{{log[1]}}</td>
                <td>{{log[2]}}</td>
                <td>{{log[3]}}</td>
            </tr>
        % end
    </table>
</div>
""")


# ==== ROUTES ====
@app.route('/')
def index():
    total_items = len(inventory.get_all_items())
    low_stock_items = inventory.get_low_stock_items()
    recent_sales = len(sales.get_sales_history(50))
    return template(HTML_INDEX, 
                    total_items=total_items,
                    low_stock=len(low_stock_items),
                    recent_sales=recent_sales,
                    low_stock_items=low_stock_items[:5])

@app.route('/inventory')
def view_inventory():
    items = inventory.get_all_items()
    return template(HTML_INVENTORY, items=items)

@app.route('/add')
def add_item_form():
    return template(HTML_ADD_ITEM)

@app.post('/add')
def add_item_submit():
    name = request.forms.get('name', '').strip()
    category = request.forms.get('category', 'other')
    stock = int(request.forms.get('stock', 0))
    buy_price = float(request.forms.get('buy_price', 0))
    sell_price = float(request.forms.get('sell_price', 0))
    description = request.forms.get('description', '').strip()
    
    if inventory.add_item(name, category, stock, buy_price, sell_price, description):
        redirect('/inventory?success=Item+added')
    else:
        redirect('/add?error=Failed+to+add+item')

@app.route('/stock')
def update_stock_form():
    return template(HTML_UPDATE_STOCK)

@app.post('/stock')
def update_stock_submit():
    item_id = int(request.forms.get('item_id', 0))
    change = int(request.forms.get('change', 0))
    notes = request.forms.get('notes', '').strip()
    
    if inventory.update_stock(item_id, change, notes):
        redirect('/inventory?success=Stock+updated')
    else:
        redirect('/stock?error=Update+failed')

@app.route('/sale')
def record_sale_form():
    return template(HTML_RECORD_SALE)

@app.post('/sale')
def record_sale_submit():
    item_id = int(request.forms.get('item_id', 0))
    quantity = int(request.forms.get('quantity', 0))
    price = float(request.forms.get('price', 0))
    notes = request.forms.get('notes', '').strip()
    
    if sales.record_sale(item_id, quantity, price, notes):
        redirect('/sales?success=Sale+recorded')
    else:
        redirect('/sale?error=Insufficient+stock+or+item+not+found')

@app.route('/sales')
def view_sales():
    sales_list = sales.get_sales_history()
    return template(HTML_SALES_HISTORY, sales=sales_list)

@app.route('/logs')
def view_logs():
    logs = logger.get_logs()
    return template(HTML_LOGS, logs=logs)

@app.route('/shutdown')
def shutdown():
    db_manager.encrypt_and_save()
    os._exit(0)

# ==== START SERVER ====
def start_server(host='127.0.0.1', port=8080):
    print(f"\n🚀 Web server running at: http://{host}:{port}")
    print("💡 Press Ctrl+C or click 'Lock & Exit' to save and encrypt database")
    run(app, host=host, port=port, quiet=True)