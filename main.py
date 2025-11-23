import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import datetime
import json
import os
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib


class OrderStatus(Enum):
    PENDING = "Pending"
    PREPARING = "Preparing"
    READY = "Ready"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


@dataclass
class MenuItem:
    id: int
    name: str
    price: float
    category: str
    available: bool = True

    def to_dict(self):
        return asdict(self)


@dataclass
class OrderItem:
    item_id: int
    name: str
    price: float
    quantity: int

    def subtotal(self) -> float:
        return self.price * self.quantity


@dataclass
class Order:
    order_id: str
    customer_name: str
    table_number: int
    items: List[OrderItem]
    status: str
    order_time: str
    notes: str = ""

    def total(self) -> float:
        return sum(item.subtotal() for item in self.items)


class DataManager:
    """Enhanced data management with better error handling and validation"""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self._ensure_directory()
        
        self.files = {
            'menu': 'menu.json',
            'orders': 'orders.json',
            'users': 'users.json',
            'payments': 'payments.json',
            'admin': 'admin.json'
        }
        
        self.cache = {}
        self.load_all()

    def _ensure_directory(self):
        """Create data directory if it doesn't exist"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _get_filepath(self, key: str) -> str:
        """Get full file path"""
        return os.path.join(self.data_dir, self.files[key])

    def load_all(self):
        """Load all data files"""
        defaults = {
            'menu': [],
            'orders': [],
            'users': {},
            'payments': [],
            'admin': {
                "username": "admin",
                "password": self._hash_password("admin123"),
                "email": "admin@restaurant.com"
            }
        }
        
        for key in self.files:
            self.cache[key] = self._load_json(key, defaults[key])

    def _load_json(self, key: str, default: Any) -> Any:
        """Load JSON file with error handling"""
        try:
            filepath = self._get_filepath(key)
            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    return json.load(f)
            return default
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading {key}: {e}")
            return default

    def save(self, key: str) -> bool:
        """Save data to JSON file"""
        try:
            filepath = self._get_filepath(key)
            with open(filepath, 'w') as f:
                json.dump(self.cache[key], f, indent=4)
            return True
        except IOError as e:
            print(f"Error saving {key}: {e}")
            return False

    def get(self, key: str) -> Any:
        """Get cached data"""
        return self.cache.get(key, [])

    def update(self, key: str, data: Any) -> bool:
        """Update cache and save"""
        self.cache[key] = data
        return self.save(key)

    @staticmethod
    def _hash_password(password: str) -> str:
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, stored_hash: str, password: str) -> bool:
        """Verify password"""
        return stored_hash == self._hash_password(password)

    def find_order(self, table_no: int) -> Optional[Dict]:
        """Find active order by table"""
        orders = self.get('orders')
        for order in orders:
            if (order['table_number'] == table_no and 
                order['status'] != OrderStatus.COMPLETED.value):
                return order
        return None

    def generate_order_id(self) -> str:
        """Generate unique order ID"""
        return f"ORD-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"


class ThemeManager:
    """Centralized theme management"""
    
    COLORS = {
        'primary': '#2E86AB',
        'success': '#06A77D',
        'danger': '#D62828',
        'warning': '#F77F00',
        'light': '#F4F4F4',
        'dark': '#1A1A1A',
        'text': '#333333'
    }
    
    FONTS = {
        'title': ('Segoe UI', 20, 'bold'),
        'heading': ('Segoe UI', 16, 'bold'),
        'subheading': ('Segoe UI', 12, 'bold'),
        'normal': ('Segoe UI', 10),
        'button': ('Segoe UI', 11)
    }

    @staticmethod
    def apply_theme(widget, widget_type='frame'):
        """Apply theme to widgets"""
        if widget_type == 'frame':
            widget.config(bg=ThemeManager.COLORS['light'])
        elif widget_type == 'button_primary':
            widget.config(bg=ThemeManager.COLORS['primary'], 
                         fg='white', font=ThemeManager.FONTS['button'])
        elif widget_type == 'button_success':
            widget.config(bg=ThemeManager.COLORS['success'], 
                         fg='white', font=ThemeManager.FONTS['button'])


class UIHelper:
    """Helper for common UI patterns"""

    @staticmethod
    def create_labeled_entry(parent, label_text: str, 
                            show_char: str = "") -> tuple:
        """Create labeled entry widget"""
        frame = tk.Frame(parent)
        frame.pack(pady=8, fill='x', padx=20)
        
        label = tk.Label(frame, text=label_text, 
                        font=('Segoe UI', 10), width=15, anchor='w')
        label.pack(side='left')
        
        entry = tk.Entry(frame, font=('Segoe UI', 10), width=30)
        if show_char:
            entry.config(show=show_char)
        entry.pack(side='left', padx=5)
        
        return frame, entry

    @staticmethod
    def create_treeview_with_scrollbar(parent, columns: List[str],
                                       col_widths: Dict[str, int],
                                       height: int = 15) -> ttk.Treeview:
        """Create treeview with scrollbar"""
        tree_frame = tk.Frame(parent)
        tree_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        tree = ttk.Treeview(tree_frame, columns=columns, 
                           show='headings', height=height)
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=col_widths.get(col, 100))
        
        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', 
                                 command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        return tree


class BaseWindow:
    """Base window class with common functionality"""

    def __init__(self, parent, title: str, width: int = 800, height: int = 600):
        if isinstance(parent, tk.Tk):
            self.window = tk.Frame(parent)
            self.window.pack(fill='both', expand=True)
            self.is_main = True
        else:
            self.window = tk.Toplevel(parent)
            self.window.title(title)
            self.window.geometry(f"{width}x{height}")
            self.is_main = False
        
        ThemeManager.apply_theme(self.window, 'frame')

    def clear(self):
        """Clear all widgets"""
        for widget in self.window.winfo_children():
            widget.destroy()

    def create_header(self, text: str):
        """Create styled header"""
        return tk.Label(self.window, text=text, 
                       font=ThemeManager.FONTS['heading'],
                       bg=ThemeManager.COLORS['primary'],
                       fg='white', pady=15)

    def create_button(self, text: str, command, 
                     button_type: str = 'normal') -> tk.Button:
        """Create styled button"""
        colors = {
            'primary': (ThemeManager.COLORS['primary'], 'white'),
            'success': (ThemeManager.COLORS['success'], 'white'),
            'danger': (ThemeManager.COLORS['danger'], 'white'),
            'warning': (ThemeManager.COLORS['warning'], 'white'),
            'normal': ('SystemButtonFace', 'black')
        }
        
        bg, fg = colors.get(button_type, colors['normal'])
        return tk.Button(self.window, text=text, command=command,
                        font=ThemeManager.FONTS['button'],
                        bg=bg, fg=fg, padx=20, pady=10,
                        cursor='hand2', relief='flat')


class CustomerManager:
    """Handle customer operations"""

    def __init__(self, data: DataManager, root, app=None):
        self.data = data
        self.root = root
        self.app = app
        self.current_order = None

    def show_page(self, main_window: BaseWindow):
        """Display customer dashboard"""
        main_window.clear()
        header = main_window.create_header("CUSTOMER DASHBOARD")
        header.pack(fill='x')

        btn_container = tk.Frame(main_window.window)
        btn_container.pack(pady=40, padx=20, fill='both', expand=True)
        ThemeManager.apply_theme(btn_container, 'frame')

        buttons_info = [
            ("View Menu", lambda: self.view_menu()),
            ("Place Order", self.place_order),
            ("View Bill", self.view_bill),
            ("Checkout", self.checkout)
        ]

        for text, cmd in buttons_info:
            btn = main_window.create_button(text, cmd, 'primary')
            btn.pack(pady=10, padx=10, fill='x', expand=False)

        back_btn = main_window.create_button("Back to Home", 
                                             lambda: self.app.show_welcome(), 'normal')
        back_btn.pack(pady=20)

    def view_menu(self):
        """Display menu in new window"""
        win = tk.Toplevel(self.root)
        win.title("Food Menu")
        win.geometry("700x600")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="FOOD MENU", font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        columns = ['ID', 'Item Name', 'Category', 'Price (Tk.)']
        col_widths = {'ID': 50, 'Item Name': 200, 'Category': 150, 'Price (Tk.)': 100}
        
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths)

        menu = self.data.get('menu')
        if menu:
            for item in menu:
                if isinstance(item, dict):
                    tree.insert('', 'end', values=(
                        item.get('id'), item.get('name'),
                        item.get('category', 'General'),
                        f"Tk.{item.get('price', 0):.2f}"
                    ))
        else:
            tk.Label(win, text="No menu items available", 
                    fg=ThemeManager.COLORS['danger']).pack(pady=20)

        tk.Button(win, text="Close", command=win.destroy).pack(pady=10)

    def place_order(self):
        """Place new order"""
        win = tk.Toplevel(self.root)
        win.title("Place Order")
        win.geometry("800x700")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="PLACE NEW ORDER",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        # Customer info section
        info_frame = tk.LabelFrame(win, text="Customer Information",
                                  font=ThemeManager.FONTS['subheading'],
                                  padx=10, pady=10)
        info_frame.pack(fill='x', padx=20, pady=10)

        _, name_entry = UIHelper.create_labeled_entry(info_frame, "Name:")
        _, table_entry = UIHelper.create_labeled_entry(info_frame, "Table No:")
        _, notes_entry = UIHelper.create_labeled_entry(info_frame, "Notes:")

        # Menu selection
        tk.Label(win, text="Select Items", 
                font=ThemeManager.FONTS['subheading']).pack(pady=(15, 5))

        menu = self.data.get('menu')
        columns = ['Item', 'Category', 'Price', 'Qty']
        col_widths = {'Item': 250, 'Category': 150, 'Price': 100, 'Qty': 80}
        
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths, height=10)

        for item in menu:
            if isinstance(item, dict):
                tree.insert('', 'end', values=(
                    item.get('name'), item.get('category', 'General'),
                    f"Tk.{item.get('price', 0):.2f}", 0
                ))

        self.current_order = {'items': []}

        # Summary text
        summary = tk.Text(win, height=5, font=('Courier', 9))
        summary.pack(fill='x', padx=20, pady=5)
        summary.insert('1.0', "Order Summary: (empty)")
        summary.config(state='disabled')

        def update_summary():
            summary.config(state='normal')
            summary.delete('1.0', 'end')
            if not self.current_order['items']:
                summary.insert('1.0', "Order Summary: (empty)")
            else:
                total = 0
                lines = ["Order Summary:\n" + "─" * 40 + "\n"]
                for item in self.current_order['items']:
                    subtotal = item['price'] * item['qty']
                    total += subtotal
                    lines.append(f"{item['name']:<25} {item['qty']:>3} × Tk.{item['price']:>6.2f} = Tk.{subtotal:>8.2f}\n")
                lines.append("─" * 40 + "\n")
                lines.append(f"{'TOTAL':<25} Tk.{total:>28.2f}")
                summary.insert('1.0', ''.join(lines))
            summary.config(state='disabled')

        def add_item():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Warning", "Select an item first")
                return

            item_data = tree.item(selected[0])['values']
            qty = simpledialog.askinteger("Quantity",
                f"Qty for {item_data[0]}:", minvalue=1, maxvalue=99)

            if qty:
                # Find price from menu
                for menu_item in menu:
                    if menu_item.get('name') == item_data[0]:
                        self.current_order['items'].append({
                            'name': item_data[0],
                            'price': menu_item.get('price', 0),
                            'qty': qty
                        })
                        break
                update_summary()

        def place():
            name = name_entry.get().strip()
            table = table_entry.get().strip()
            notes = notes_entry.get().strip()

            if not name or not table:
                messagebox.showerror("Error", "Fill name and table number")
                return

            if not self.current_order['items']:
                messagebox.showerror("Error", "Add items to order")
                return

            try:
                table_no = int(table)
                if table_no < 1:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Error", "Invalid table number")
                return

            if self.data.find_order(table_no):
                messagebox.showerror("Error", f"Table {table_no} occupied")
                return

            order = {
                'order_id': self.data.generate_order_id(),
                'customer_name': name,
                'table_number': table_no,
                'items': self.current_order['items'],
                'status': OrderStatus.PENDING.value,
                'order_time': datetime.datetime.now().isoformat(),
                'notes': notes
            }

            orders = self.data.get('orders')
            orders.append(order)
            self.data.update('orders', orders)

            messagebox.showinfo("Success",
                f"Order placed!\nTable: {table_no}\nItems: {len(self.current_order['items'])}")
            win.destroy()

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Add Item", command=add_item,
                 bg=ThemeManager.COLORS['warning'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Place Order", command=place,
                 bg=ThemeManager.COLORS['success'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Cancel", command=win.destroy,
                 bg=ThemeManager.COLORS['danger'], fg='white').pack(side='left', padx=5)

    def view_bill(self):
        """Show bill for table"""
        table_no = simpledialog.askinteger("View Bill",
            "Enter table number:", minvalue=1)

        if not table_no:
            return

        order = self.data.find_order(table_no)
        if not order:
            messagebox.showerror("Error", f"No active order for table {table_no}")
            return

        self._show_bill_window(order)

    def _show_bill_window(self, order: Dict):
        """Display bill"""
        win = tk.Toplevel(self.root)
        win.title(f"Bill - Table {order['table_number']}")
        win.geometry("700x600")
        ThemeManager.apply_theme(win, 'frame')

        # Header
        tk.Label(win, text=f"BILL - TABLE {order['table_number']}",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        info_frame = tk.Frame(win)
        info_frame.pack(fill='x', padx=20, pady=10)
        tk.Label(info_frame, text=f"Customer: {order['customer_name']}",
                font=('Segoe UI', 11)).pack(anchor='w')
        tk.Label(info_frame, text=f"Order Time: {order['order_time'][:19]}",
                font=('Segoe UI', 10)).pack(anchor='w')

        # Bill items
        columns = ['Item', 'Qty', 'Unit Price', 'Subtotal']
        col_widths = {'Item': 250, 'Qty': 80, 'Unit Price': 120, 'Subtotal': 120}
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths)

        total = 0
        for item in order['items']:
            subtotal = item['price'] * item['qty']
            total += subtotal
            tree.insert('', 'end', values=(
                item['name'], item['qty'],
                f"Tk.{item['price']:.2f}",
                f"Tk.{subtotal:.2f}"
            ))

        # Total
        total_frame = tk.Frame(win, bg=ThemeManager.COLORS['success'])
        total_frame.pack(fill='x', padx=20, pady=10)
        tk.Label(total_frame, text=f"TOTAL: Tk.{total:.2f}",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['success'], fg='white',
                pady=15).pack()

        tk.Button(win, text="Close", command=win.destroy).pack(pady=10)

    def checkout(self):
        """Checkout and process payment"""
        table_no = simpledialog.askinteger("Checkout",
            "Enter table number:", minvalue=1)

        if not table_no:
            return

        order = self.data.find_order(table_no)
        if not order:
            messagebox.showerror("Error", f"No active order for table {table_no}")
            return

        total = sum(item['price'] * item['qty'] for item in order['items'])
        self._process_payment(order, total)

    def _process_payment(self, order: Dict, total: float):
        """Handle payment"""
        win = tk.Toplevel(self.root)
        win.title("Payment Processing")
        win.geometry("500x400")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="PAYMENT",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        info_frame = tk.LabelFrame(win, text="Order Details", padx=10, pady=10)
        info_frame.pack(fill='x', padx=20, pady=10)

        tk.Label(info_frame, text=f"Customer: {order['customer_name']}",
                font=('Segoe UI', 11)).pack(anchor='w')
        tk.Label(info_frame, text=f"Table: {order['table_number']}",
                font=('Segoe UI', 11)).pack(anchor='w')
        tk.Label(info_frame, text=f"Items: {len(order['items'])}",
                font=('Segoe UI', 11)).pack(anchor='w')

        tk.Label(win, text=f"Total Amount: Tk.{total:.2f}",
                font=ThemeManager.FONTS['heading'],
                fg=ThemeManager.COLORS['success']).pack(pady=15)

        payment_frame = tk.Frame(win)
        payment_frame.pack(pady=10)
        tk.Label(payment_frame, text="Amount Paid (Tk.):",
                font=('Segoe UI', 11)).pack(side='left', padx=5)
        amount_entry = tk.Entry(payment_frame, font=('Segoe UI', 12), width=15)
        amount_entry.pack(side='left', padx=5)
        amount_entry.focus()

        result_label = tk.Label(win, text="", font=('Segoe UI', 11))
        result_label.pack(pady=10)

        def process_payment():
            try:
                paid = float(amount_entry.get())
                if paid < 0:
                    raise ValueError

                if paid < total:
                    remaining = total - paid
                    result_label.config(
                        text=f"Insufficient by Tk.{remaining:.2f}",
                        fg=ThemeManager.COLORS['danger'])
                    return

                change = paid - total

                # Save payment
                record = {
                    'order_id': order['order_id'],
                    'customer_name': order['customer_name'],
                    'table_number': order['table_number'],
                    'total': total,
                    'paid': paid,
                    'change': change,
                    'timestamp': datetime.datetime.now().isoformat()
                }

                payments = self.data.get('payments')
                payments.append(record)
                self.data.update('payments', payments)

                # Mark order completed
                orders = self.data.get('orders')
                for o in orders:
                    if o['order_id'] == order['order_id']:
                        o['status'] = OrderStatus.COMPLETED.value
                self.data.update('orders', orders)

                msg = f"✓ Payment Successful!\n\nPaid: Tk.{paid:.2f}"
                if change > 0:
                    msg += f"\nChange: Tk.{change:.2f}"
                else:
                    msg += "\nNo change needed"

                messagebox.showinfo("Success", msg)
                win.destroy()

            except ValueError:
                messagebox.showerror("Error", "Enter valid amount")

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=15)

        tk.Button(btn_frame, text="Process", command=process_payment,
                 bg=ThemeManager.COLORS['success'], fg='white',
                 width=12).pack(side='left', padx=5)
        tk.Button(btn_frame, text="Cancel", command=win.destroy,
                 bg=ThemeManager.COLORS['danger'], fg='white',
                 width=12).pack(side='left', padx=5)

        amount_entry.bind('<Return>', lambda e: process_payment())


class StaffManager:
    """Handle staff operations"""

    def __init__(self, data: DataManager, root, app=None):
        self.data = data
        self.root = root
        self.app = app

    def login(self, on_success):
        """Staff login"""
        win = tk.Toplevel(self.root)
        win.title("Staff Login")
        win.geometry("400x280")
        win.transient(self.root)
        win.grab_set()
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="STAFF LOGIN",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        _, user_entry = UIHelper.create_labeled_entry(win, "Username:")
        _, pass_entry = UIHelper.create_labeled_entry(win, "Password:", '*')

        def attempt_login():
            users = self.data.get('users')
            username = user_entry.get()
            password = pass_entry.get()

            if username in users and users[username]['password'] == self.data._hash_password(password):
                win.destroy()
                on_success()
            else:
                messagebox.showerror("Error", "Invalid credentials")
                pass_entry.delete(0, 'end')
                user_entry.focus()

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="Login", command=attempt_login,
                 bg=ThemeManager.COLORS['success'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side='left', padx=5)

        pass_entry.bind('<Return>', lambda e: attempt_login())

    def show_page(self, main_window: BaseWindow):
        """Staff dashboard"""
        main_window.clear()
        header = main_window.create_header("STAFF DASHBOARD")
        header.pack(fill='x')

        btn_container = tk.Frame(main_window.window)
        btn_container.pack(pady=40, padx=20, fill='both', expand=True)
        ThemeManager.apply_theme(btn_container, 'frame')

        buttons_info = [
            ("Add Menu Item", self.add_menu_item),
            ("Edit Menu Item", self.edit_menu_item),
            ("Delete Menu Item", self.delete_menu_item),
            ("View Orders", self.view_orders)
        ]

        for text, cmd in buttons_info:
            btn = main_window.create_button(text, cmd, 'primary')
            btn.pack(pady=10, padx=10, fill='x', expand=False)

        back_btn = main_window.create_button("Back", 
                                            lambda: self.app.show_welcome(), 'normal')
        back_btn.pack(pady=20)

    def add_menu_item(self):
        """Add menu item"""
        win = tk.Toplevel(self.root)
        win.title("Add Menu Item")
        win.geometry("450x350")
        win.transient(self.root)
        win.grab_set()
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="ADD NEW MENU ITEM",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        _, name_entry = UIHelper.create_labeled_entry(win, "Item Name:")
        _, price_entry = UIHelper.create_labeled_entry(win, "Price (Tk.):")
        _, category_entry = UIHelper.create_labeled_entry(win, "Category:")

        def add():
            name = name_entry.get().strip()
            price_str = price_entry.get().strip()
            category = category_entry.get().strip() or "General"

            if not name or not price_str:
                messagebox.showerror("Error", "Fill all fields")
                return

            try:
                price = float(price_str)
                if price <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Error", "Invalid price")
                return

            menu = self.data.get('menu')

            if any(item.get('name', '').lower() == name.lower() for item in menu):
                messagebox.showerror("Error", "Item already exists")
                return

            new_id = max([item.get('id', 0) for item in menu], default=0) + 1
            menu.append({
                'id': new_id,
                'name': name,
                'price': price,
                'category': category,
                'available': True
            })

            self.data.update('menu', menu)
            messagebox.showinfo("Success", f"Added '{name}' - Tk.{price:.2f}")
            win.destroy()

        tk.Button(win, text="Add Item", command=add,
                 bg=ThemeManager.COLORS['success'], fg='white',
                 width=15).pack(pady=20)

    def edit_menu_item(self):
        """Edit menu item"""
        menu = self.data.get('menu')

        if not menu:
            messagebox.showinfo("Info", "Menu is empty")
            return

        win = tk.Toplevel(self.root)
        win.title("Edit Menu Item")
        win.geometry("700x550")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="EDIT MENU ITEM",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        columns = ['ID', 'Item Name', 'Category', 'Price (Tk.)']
        col_widths = {'ID': 50, 'Item Name': 200, 'Category': 150, 'Price (Tk.)': 100}
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths)

        for item in menu:
            tree.insert('', 'end', values=(
                item.get('id'), item.get('name'),
                item.get('category', 'General'),
                f"{item.get('price', 0):.2f}"
            ))

        def edit_selected():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Warning", "Select an item")
                return

            values = tree.item(selected[0])['values']
            item_id = values[0]
            item_name = values[1]

            new_price = simpledialog.askfloat(
                "Edit Price",
                f"New price for '{item_name}':",
                minvalue=0.01)

            if new_price is None:
                return

            for item in menu:
                if item['id'] == item_id:
                    item['price'] = new_price
                    break

            self.data.update('menu', menu)
            tree.item(selected[0], values=(item_id, item_name,
                values[2], f"{new_price:.2f}"))
            messagebox.showinfo("Success", f"Updated to Tk.{new_price:.2f}")

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Edit Selected", command=edit_selected,
                 bg=ThemeManager.COLORS['warning'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Close", command=win.destroy).pack(side='left', padx=5)

    def delete_menu_item(self):
        """Delete menu item"""
        menu = self.data.get('menu')

        if not menu:
            messagebox.showinfo("Info", "Menu is empty")
            return

        win = tk.Toplevel(self.root)
        win.title("Delete Menu Item")
        win.geometry("700x550")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="DELETE MENU ITEM",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['danger'], fg='white',
                pady=10).pack(fill='x')

        columns = ['ID', 'Item Name', 'Category', 'Price (Tk.)']
        col_widths = {'ID': 50, 'Item Name': 200, 'Category': 150, 'Price (Tk.)': 100}
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths)

        def refresh_tree():
            tree.delete(*tree.get_children())
            for item in menu:
                tree.insert('', 'end', values=(
                    item.get('id'), item.get('name'),
                    item.get('category', 'General'),
                    f"{item.get('price', 0):.2f}"
                ))

        refresh_tree()

        def delete_selected():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Warning", "Select an item")
                return

            values = tree.item(selected[0])['values']
            item_id = values[0]
            item_name = values[1]

            if messagebox.askyesno("Confirm", f"Delete '{item_name}'?"):
                menu[:] = [item for item in menu if item['id'] != item_id]
                self.data.update('menu', menu)
                refresh_tree()
                messagebox.showinfo("Success", f"Deleted '{item_name}'")

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Delete Selected", command=delete_selected,
                 bg=ThemeManager.COLORS['danger'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Close", command=win.destroy).pack(side='left', padx=5)

    def view_orders(self):
        """View all orders"""
        win = tk.Toplevel(self.root)
        win.title("View Orders")
        win.geometry("900x600")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="ALL ORDERS",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        columns = ['Order ID', 'Customer', 'Table', 'Items', 'Total', 'Status', 'Time']
        col_widths = {'Order ID': 120, 'Customer': 120, 'Table': 60,
                     'Items': 60, 'Total': 80, 'Status': 100, 'Time': 150}
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths)

        orders = self.data.get('orders')
        for order in orders:
            total = sum(item['price'] * item['qty'] for item in order.get('items', []))
            time_str = order['order_time'][:16] if 'order_time' in order else "N/A"
            tree.insert('', 'end', values=(
                order.get('order_id', 'N/A'),
                order.get('customer_name', 'N/A'),
                order.get('table_number', 'N/A'),
                len(order.get('items', [])),
                f"Tk.{total:.2f}",
                order.get('status', 'N/A'),
                time_str
            ))

        def update_status():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Warning", "Select an order")
                return

            values = tree.item(selected[0])['values']
            order_id = values[0]

            status_window = tk.Toplevel(win)
            status_window.title("Update Status")
            status_window.geometry("300x250")

            tk.Label(status_window, text="Select New Status",
                    font=ThemeManager.FONTS['subheading']).pack(pady=10)

            status_var = tk.StringVar()
            for status in [s.value for s in OrderStatus]:
                tk.Radiobutton(status_window, text=status,
                             variable=status_var, value=status).pack(anchor='w', padx=20)

            def save_status():
                new_status = status_var.get()
                if not new_status:
                    messagebox.showwarning("Warning", "Select a status")
                    return

                for order in orders:
                    if order['order_id'] == order_id:
                        order['status'] = new_status
                        break

                self.data.update('orders', orders)
                status_window.destroy()
                refresh_tree()
                messagebox.showinfo("Success", "Status updated")

            tk.Button(status_window, text="Save", command=save_status,
                     bg=ThemeManager.COLORS['success'], fg='white',
                     width=15).pack(pady=20)

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Update Status", command=update_status,
                 bg=ThemeManager.COLORS['warning'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Refresh", command=lambda: refresh_tree(),
                 bg=ThemeManager.COLORS['primary'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Close", command=win.destroy).pack(side='left', padx=5)

        def refresh_tree():
            tree.delete(*tree.get_children())
            orders = self.data.get('orders')
            for order in orders:
                total = sum(item['price'] * item['qty'] for item in order.get('items', []))
                time_str = order['order_time'][:16] if 'order_time' in order else "N/A"
                tree.insert('', 'end', values=(
                    order.get('order_id', 'N/A'),
                    order.get('customer_name', 'N/A'),
                    order.get('table_number', 'N/A'),
                    len(order.get('items', [])),
                    f"Tk.{total:.2f}",
                    order.get('status', 'N/A'),
                    time_str
                ))


class AdminManager:
    """Handle admin operations"""

    def __init__(self, data: DataManager, root, app=None):
        self.data = data
        self.root = root
        self.app = app

    def login(self, on_success):
        """Admin login"""
        win = tk.Toplevel(self.root)
        win.title("Admin Login")
        win.geometry("400x300")
        win.transient(self.root)
        win.grab_set()
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="ADMIN LOGIN",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        _, user_entry = UIHelper.create_labeled_entry(win, "Username:")
        _, pass_entry = UIHelper.create_labeled_entry(win, "Password:", '*')

        def attempt_login():
            admin = self.data.get('admin')
            username = user_entry.get()
            password = pass_entry.get()

            if (username == admin.get('username') and 
                self.data.verify_password(admin.get('password', ''), password)):
                win.destroy()
                on_success()
            else:
                messagebox.showerror("Error", "Invalid credentials")
                pass_entry.delete(0, 'end')
                user_entry.focus()

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=20)

        tk.Button(btn_frame, text="Login", command=attempt_login,
                 bg=ThemeManager.COLORS['success'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side='left', padx=5)

        pass_entry.bind('<Return>', lambda e: attempt_login())

    def show_page(self, main_window: BaseWindow):
        """Admin dashboard"""
        main_window.clear()
        header = main_window.create_header("ADMIN DASHBOARD")
        header.pack(fill='x')

        btn_container = tk.Frame(main_window.window)
        btn_container.pack(pady=40, padx=20, fill='both', expand=True)
        ThemeManager.apply_theme(btn_container, 'frame')

        buttons_info = [
            ("Manage Staff", self.manage_staff),
            ("View Reports", self.view_reports),
            ("Change Password", self.change_password),
            ("View Orders", self.view_all_orders)
        ]

        for text, cmd in buttons_info:
            btn = main_window.create_button(text, cmd, 'primary')
            btn.pack(pady=10, padx=10, fill='x', expand=False)

        back_btn = main_window.create_button("Back", 
                                            lambda: self.app.show_welcome(), 'normal')
        back_btn.pack(pady=20)

    def manage_staff(self):
        """Manage staff members"""
        win = tk.Toplevel(self.root)
        win.title("Staff Management")
        win.geometry("600x550")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="STAFF MANAGEMENT",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        columns = ['Username', 'Email', 'Role']
        col_widths = {'Username': 200, 'Email': 250, 'Role': 100}
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths)

        def refresh_tree():
            tree.delete(*tree.get_children())
            users = self.data.get('users')
            for username, user_data in users.items():
                tree.insert('', 'end', values=(
                    username,
                    user_data.get('email', 'N/A'),
                    user_data.get('role', 'staff')
                ))

        refresh_tree()

        def add_staff():
            add_win = tk.Toplevel(win)
            add_win.title("Add Staff")
            add_win.geometry("400x300")
            add_win.transient(win)
            add_win.grab_set()

            tk.Label(add_win, text="ADD NEW STAFF",
                    font=ThemeManager.FONTS['subheading']).pack(pady=10)

            _, user_entry = UIHelper.create_labeled_entry(add_win, "Username:")
            _, email_entry = UIHelper.create_labeled_entry(add_win, "Email:")
            _, pass_entry = UIHelper.create_labeled_entry(add_win, "Password:", '*')

            def save():
                username = user_entry.get().strip()
                email = email_entry.get().strip()
                password = pass_entry.get().strip()

                if not all([username, email, password]):
                    messagebox.showerror("Error", "Fill all fields")
                    return

                users = self.data.get('users')
                if username in users:
                    messagebox.showerror("Error", "Username exists")
                    return

                users[username] = {
                    'password': self.data._hash_password(password),
                    'email': email,
                    'role': 'staff'
                }
                self.data.update('users', users)
                refresh_tree()
                add_win.destroy()
                messagebox.showinfo("Success", "Staff added")

            tk.Button(add_win, text="Add", command=save,
                     bg=ThemeManager.COLORS['success'], fg='white',
                     width=15).pack(pady=20)

        def delete_staff():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Warning", "Select staff")
                return

            username = tree.item(selected[0])['values'][0]
            if messagebox.askyesno("Confirm", f"Delete '{username}'?"):
                users = self.data.get('users')
                del users[username]
                self.data.update('users', users)
                refresh_tree()
                messagebox.showinfo("Success", "Staff deleted")

        btn_frame = tk.Frame(win)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Add Staff", command=add_staff,
                 bg=ThemeManager.COLORS['success'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Delete Staff", command=delete_staff,
                 bg=ThemeManager.COLORS['danger'], fg='white').pack(side='left', padx=5)
        tk.Button(btn_frame, text="Close", command=win.destroy).pack(side='left', padx=5)

    def view_reports(self):
        """View payment and sales reports"""
        win = tk.Toplevel(self.root)
        win.title("Business Reports")
        win.geometry("950x650")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="PAYMENT RECORDS & REPORTS",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        columns = ['Order ID', 'Customer', 'Table', 'Total', 'Paid', 'Change', 'DateTime']
        col_widths = {'Order ID': 120, 'Customer': 120, 'Table': 60, 'Total': 80,
                     'Paid': 80, 'Change': 80, 'DateTime': 180}
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths, height=16)

        payments = self.data.get('payments')
        total_revenue = 0
        total_change = 0

        for record in payments:
            time_str = record.get('timestamp', '')[:19] if 'timestamp' in record else 'N/A'
            tree.insert('', 'end', values=(
                record.get('order_id', 'N/A'),
                record.get('customer_name', 'N/A'),
                record.get('table_number', 'N/A'),
                f"Tk.{record.get('total', 0):.2f}",
                f"Tk.{record.get('paid', 0):.2f}",
                f"Tk.{record.get('change', 0):.2f}",
                time_str
            ))
            total_revenue += record.get('total', 0)
            total_change += record.get('change', 0)

        summary_frame = tk.Frame(win, bg=ThemeManager.COLORS['primary'])
        summary_frame.pack(fill='x', padx=20, pady=10)

        summary_text = (f"Total Transactions: {len(payments)} | "
                       f"Total Revenue: Tk.{total_revenue:.2f} | "
                       f"Total Change Given: Tk.{total_change:.2f} | "
                       f"Net Income: Tk.{total_revenue - total_change:.2f}")

        tk.Label(summary_frame, text=summary_text,
                font=ThemeManager.FONTS['subheading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=12).pack()

        tk.Button(win, text="Close", command=win.destroy).pack(pady=10)

    def change_password(self):
        """Change admin password"""
        win = tk.Toplevel(self.root)
        win.title("Change Password")
        win.geometry("400x350")
        win.transient(self.root)
        win.grab_set()
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="CHANGE ADMIN PASSWORD",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        _, curr_pass = UIHelper.create_labeled_entry(win, "Current:", '*')
        _, new_pass = UIHelper.create_labeled_entry(win, "New:", '*')
        _, conf_pass = UIHelper.create_labeled_entry(win, "Confirm:", '*')

        def change():
            admin = self.data.get('admin')

            if not self.data.verify_password(admin.get('password', ''), curr_pass.get()):
                messagebox.showerror("Error", "Wrong current password")
                return

            if not new_pass.get():
                messagebox.showerror("Error", "New password empty")
                return

            if new_pass.get() != conf_pass.get():
                messagebox.showerror("Error", "Passwords don't match")
                return

            admin['password'] = self.data._hash_password(new_pass.get())
            self.data.update('admin', admin)
            messagebox.showinfo("Success", "Password changed!")
            win.destroy()

        tk.Button(win, text="Change Password", command=change,
                 bg=ThemeManager.COLORS['success'], fg='white',
                 width=18).pack(pady=20)

    def view_all_orders(self):
        """View all orders with details"""
        win = tk.Toplevel(self.root)
        win.title("All Orders")
        win.geometry("900x600")
        ThemeManager.apply_theme(win, 'frame')

        tk.Label(win, text="ALL ORDERS",
                font=ThemeManager.FONTS['heading'],
                bg=ThemeManager.COLORS['primary'], fg='white',
                pady=10).pack(fill='x')

        columns = ['Order ID', 'Customer', 'Table', 'Items', 'Total', 'Status', 'Time']
        col_widths = {'Order ID': 120, 'Customer': 120, 'Table': 60,
                     'Items': 60, 'Total': 80, 'Status': 100, 'Time': 150}
        tree = UIHelper.create_treeview_with_scrollbar(win, columns, col_widths)

        orders = self.data.get('orders')
        for order in orders:
            total = sum(item['price'] * item['qty'] for item in order.get('items', []))
            time_str = order['order_time'][:16] if 'order_time' in order else "N/A"
            tree.insert('', 'end', values=(
                order.get('order_id', 'N/A'),
                order.get('customer_name', 'N/A'),
                order.get('table_number', 'N/A'),
                len(order.get('items', [])),
                f"Tk.{total:.2f}",
                order.get('status', 'N/A'),
                time_str
            ))

        tk.Button(win, text="Close", command=win.destroy).pack(pady=10)


class RestaurantSystem:
    """Main application controller"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍽️  BD Restaurant Management System")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        self.data = DataManager()
        self.current_window = None

        self.customer_mgr = CustomerManager(self.data, self.root, self)
        self.admin_mgr = AdminManager(self.data, self.root, self)
        self.staff_mgr = StaffManager(self.data, self.root, self)

    def show_welcome(self):
        """Show welcome screen"""
        # Clear all widgets
        for widget in self.root.winfo_children():
            widget.destroy()

        # Create welcome screen
        welcome_frame = tk.Frame(self.root)
        welcome_frame.pack(fill='both', expand=True)
        ThemeManager.apply_theme(welcome_frame, 'frame')

        # Title
        tk.Label(welcome_frame, text="🍽️ Welcome to",
                font=('Segoe UI', 24), bg=ThemeManager.COLORS['light']).pack(pady=(60, 10))
        tk.Label(welcome_frame, text="BD Restaurant",
                font=ThemeManager.FONTS['title'],
                fg=ThemeManager.COLORS['primary'],
                bg=ThemeManager.COLORS['light']).pack(pady=10)
        tk.Label(welcome_frame, text="Management System",
                font=('Segoe UI', 16), fg='gray',
                bg=ThemeManager.COLORS['light']).pack(pady=10)

        # Menu buttons
        customer_btn = tk.Button(welcome_frame, text="👤 Customer Portal",
                                command=self.show_customer_interface,
                                font=ThemeManager.FONTS['button'],
                                bg=ThemeManager.COLORS['primary'], fg='white',
                                width=20, pady=15, cursor='hand2')
        customer_btn.pack(pady=10)

        admin_login = tk.Button(welcome_frame,
                               text="🔐 Admin Portal",
                               command=lambda: self.admin_mgr.login(
                                   lambda: self.admin_mgr.show_page(
                                       self.get_current_window())),
                               font=ThemeManager.FONTS['button'],
                               bg=ThemeManager.COLORS['success'], fg='white',
                               width=20, pady=15, cursor='hand2')
        admin_login.pack(pady=10)

        staff_login = tk.Button(welcome_frame,
                               text="👨‍💼 Staff Portal",
                               command=lambda: self.staff_mgr.login(
                                   lambda: self.staff_mgr.show_page(
                                       self.get_current_window())),
                               font=ThemeManager.FONTS['button'],
                               bg=ThemeManager.COLORS['warning'], fg='white',
                               width=20, pady=15, cursor='hand2')
        staff_login.pack(pady=10)

        exit_btn = tk.Button(welcome_frame, text="❌ Exit",
                            command=self.root.quit,
                            font=ThemeManager.FONTS['button'],
                            bg=ThemeManager.COLORS['danger'], fg='white',
                            width=20, pady=15, cursor='hand2')
        exit_btn.pack(pady=10)

        # Footer
        tk.Label(welcome_frame, text="© 2024 BD Restaurant Management | Secure & Efficient",
                font=('Segoe UI', 9), fg='gray',
                bg=ThemeManager.COLORS['light']).pack(side='bottom', pady=20)

    def show_customer_interface(self):
        """Show customer interface - no login required"""
        for widget in self.root.winfo_children():
            widget.destroy()

        main_frame = BaseWindow(self.root, "Customer Portal", 900, 700)
        self.customer_mgr.show_page(main_frame)

    def get_current_window(self) -> BaseWindow:
        """Get current window for nested operations"""
        for widget in self.root.winfo_children():
            widget.destroy()
        return BaseWindow(self.root, "Dashboard", 900, 700)

    def run(self):
        """Start application"""
        self.show_welcome()
        self.root.mainloop()


if __name__ == "__main__":
    try:
        app = RestaurantSystem()
        app.run()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
