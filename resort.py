import heapq
import json
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

import customtkinter as ctk


BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
RESORT_DATA_PATH = DATA_DIR / "resorts.json"
BOOKINGS_PATH = DATA_DIR / "bookings.json"

DEFAULT_RESORT_DATA = {
    "points": [
        "Dhaka",
        "Narayanganj",
        "Cumilla",
        "Chattogram",
        "Cox's Bazar",
        "Sylhet",
        "Moulvibazar",
        "Rajshahi",
        "Khulna",
        "Barishal",
    ],
    "edges": [
        {"from": "Dhaka", "to": "Narayanganj", "distance": 16},
        {"from": "Dhaka", "to": "Cumilla", "distance": 97},
        {"from": "Cumilla", "to": "Chattogram", "distance": 149},
        {"from": "Chattogram", "to": "Cox's Bazar", "distance": 150},
        {"from": "Dhaka", "to": "Sylhet", "distance": 245},
        {"from": "Sylhet", "to": "Moulvibazar", "distance": 60},
        {"from": "Moulvibazar", "to": "Cumilla", "distance": 170},
        {"from": "Dhaka", "to": "Rajshahi", "distance": 245},
        {"from": "Dhaka", "to": "Khulna", "distance": 266},
        {"from": "Khulna", "to": "Barishal", "distance": 120},
        {"from": "Barishal", "to": "Cumilla", "distance": 190},
    ],
    "resorts": [
        {"name": "Resort 1", "location": "Cox's Bazar", "price": 8500.0},
        {"name": "Resort 2", "location": "Sylhet", "price": 6200.0},
        {"name": "Resort 3", "location": "Khulna", "price": 4900.0},
    ],
}


def default_resort_data():
    return json.loads(json.dumps(DEFAULT_RESORT_DATA))


def ensure_data_files():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not RESORT_DATA_PATH.exists():
        RESORT_DATA_PATH.write_text(
            json.dumps(default_resort_data(), indent=2), encoding="utf-8"
        )

    if not BOOKINGS_PATH.exists():
        BOOKINGS_PATH.write_text("[]\n", encoding="utf-8")


def load_resort_data():
    ensure_data_files()

    try:
        with RESORT_DATA_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError):
        data = default_resort_data()
        RESORT_DATA_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    if not isinstance(data, dict):
        data = default_resort_data()

    data.setdefault("points", [])
    data.setdefault("edges", [])
    data.setdefault("resorts", [])
    return data


def load_bookings():
    ensure_data_files()

    try:
        with BOOKINGS_PATH.open("r", encoding="utf-8") as file:
            bookings = json.load(file)
    except (OSError, json.JSONDecodeError):
        bookings = []

    if not isinstance(bookings, list):
        bookings = []

    return bookings


def save_bookings(bookings):
    with BOOKINGS_PATH.open("w", encoding="utf-8") as file:
        json.dump(bookings, file, indent=2)


def append_booking(booking):
    bookings = load_bookings()
    bookings.append(booking)
    save_bookings(bookings)


def build_graph(edges, points):
    graph = {point: [] for point in points}

    for edge in edges:
        start = edge.get("from")
        end = edge.get("to")

        if not start or not end:
            continue

        try:
            distance = float(edge.get("distance", 0))
        except (TypeError, ValueError):
            continue

        if distance <= 0:
            continue

        graph.setdefault(start, []).append((end, distance))
        graph.setdefault(end, []).append((start, distance))

    return graph


def dijkstra(graph, start_node):
    distances = {node: float("inf") for node in graph}
    previous_nodes = {node: None for node in graph}

    if start_node not in graph:
        return distances, previous_nodes

    distances[start_node] = 0.0
    priority_queue = [(0.0, start_node)]

    while priority_queue:
        current_distance, current_node = heapq.heappop(priority_queue)

        if current_distance > distances[current_node]:
            continue

        for neighbor, edge_distance in graph[current_node]:
            candidate_distance = current_distance + edge_distance

            if candidate_distance < distances.get(neighbor, float("inf")):
                distances[neighbor] = candidate_distance
                previous_nodes[neighbor] = current_node
                heapq.heappush(priority_queue, (candidate_distance, neighbor))

    return distances, previous_nodes


def reconstruct_path(previous_nodes, start_node, end_node):
    if start_node == end_node:
        return [start_node]

    if end_node not in previous_nodes:
        return []

    path = []
    node = end_node

    while node is not None:
        path.append(node)

        if node == start_node:
            break

        node = previous_nodes.get(node)

    if not path or path[-1] != start_node:
        return []

    path.reverse()
    return path


def merge_sort_resorts_by_price(resorts):
    if len(resorts) <= 1:
        return resorts[:]

    middle = len(resorts) // 2
    left_half = merge_sort_resorts_by_price(resorts[:middle])
    right_half = merge_sort_resorts_by_price(resorts[middle:])

    merged = []
    left_index = 0
    right_index = 0

    while left_index < len(left_half) and right_index < len(right_half):
        left_price = float(left_half[left_index].get("price", 0))
        right_price = float(right_half[right_index].get("price", 0))

        if left_price <= right_price:
            merged.append(left_half[left_index])
            left_index += 1
        else:
            merged.append(right_half[right_index])
            right_index += 1

    merged.extend(left_half[left_index:])
    merged.extend(right_half[right_index:])
    return merged


class ResortBookingApp(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        super().__init__()

        self.title("Resort Booking Bangladesh")
        self.geometry("860x640")
        self.minsize(760, 560)

        self.resort_data = load_resort_data()
        self.resorts = self.resort_data.get("resorts", [])
        self.sorted_resorts = merge_sort_resorts_by_price(self.resorts)

        self.resort_lookup = {
            resort.get("name"): resort
            for resort in self.resorts
            if isinstance(resort, dict) and resort.get("name")
        }
        self.resort_names = [
            resort.get("name") for resort in self.sorted_resorts if resort.get("name")
        ]

        points = set(self.resort_data.get("points", []))

        for resort in self.resorts:
            location = resort.get("location")
            if location:
                points.add(location)

        for edge in self.resort_data.get("edges", []):
            if edge.get("from"):
                points.add(edge["from"])
            if edge.get("to"):
                points.add(edge["to"])

        self.graph = build_graph(self.resort_data.get("edges", []), sorted(points))
        self.locations = sorted(self.graph.keys())

        self.current_location_var = ctk.StringVar(
            value=self.locations[0] if self.locations else ""
        )
        self.guest_name_var = ctk.StringVar()
        self.phone_var = ctk.StringVar()
        self.check_in_var = ctk.StringVar()
        self.selected_resort_var = ctk.StringVar(
            value=self.resort_names[0] if self.resort_names else ""
        )
        self.price_var = ctk.StringVar()
        self.nearest_result_var = ctk.StringVar(
            value="Select your location, then click Find Nearest Resort."
        )

        self.price_table = None
        self.history_table = None

        self.create_widgets()
        self.update_price_from_selection(self.selected_resort_var.get())
        self.populate_price_table()
        self.populate_history_table()

    def create_widgets(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=65)
        self.grid_rowconfigure(2, weight=35)

        table_style = ttk.Style()
        try:
            table_style.theme_use("clam")
        except Exception:
            pass
        table_style.configure("Treeview", font=("Segoe UI", 10), rowheight=25)
        table_style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        title_label = ctk.CTkLabel(
            self,
            text="Minimal Resort Booking",
            font=("Segoe UI", 28, "bold"),
        )
        title_label.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="w")

        top_frame = ctk.CTkFrame(self, corner_radius=14)
        top_frame.grid(row=1, column=0, padx=16, pady=8, sticky="nsew")
        top_frame.grid_propagate(False)
        top_frame.grid_columnconfigure(0, weight=1)
        top_frame.grid_columnconfigure(1, weight=1)
        top_frame.grid_rowconfigure(0, weight=1)

        route_frame = ctk.CTkFrame(top_frame)
        route_frame.grid(row=0, column=0, padx=(12, 6), pady=12, sticky="nsew")
        route_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            route_frame,
            text="Nearest Resort (Dijkstra)",
            font=("Segoe UI", 18, "bold"),
        ).grid(row=0, column=0, padx=12, pady=(12, 6), sticky="w")

        ctk.CTkLabel(route_frame, text="Your location").grid(
            row=1, column=0, padx=12, pady=(6, 4), sticky="w"
        )

        self.location_menu = ctk.CTkOptionMenu(
            route_frame,
            variable=self.current_location_var,
            values=self.locations if self.locations else ["No location"],
        )
        self.location_menu.grid(row=2, column=0, padx=12, pady=4, sticky="ew")

        ctk.CTkButton(
            route_frame,
            text="Find Nearest Resort",
            command=self.find_nearest_resort,
        ).grid(row=3, column=0, padx=12, pady=8, sticky="ew")

        ctk.CTkLabel(
            route_frame,
            textvariable=self.nearest_result_var,
            justify="left",
            wraplength=380,
        ).grid(row=4, column=0, padx=12, pady=(4, 12), sticky="w")

        booking_frame = ctk.CTkScrollableFrame(top_frame, width=320, corner_radius=12)
        booking_frame.grid(row=0, column=1, padx=(6, 12), pady=12, sticky="nsew")
        booking_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            booking_frame,
            text="Book Resort",
            font=("Segoe UI", 18, "bold"),
        ).grid(row=0, column=0, padx=12, pady=(12, 6), sticky="w")

        ctk.CTkLabel(booking_frame, text="Guest Name").grid(
            row=1, column=0, padx=12, pady=(4, 2), sticky="w"
        )

        ctk.CTkEntry(
            booking_frame,
            textvariable=self.guest_name_var,
        ).grid(row=2, column=0, padx=12, pady=(0, 4), sticky="ew")

        ctk.CTkLabel(booking_frame, text="Guest Phone").grid(
            row=3, column=0, padx=12, pady=(4, 2), sticky="w"
        )

        ctk.CTkEntry(
            booking_frame,
            textvariable=self.phone_var,
        ).grid(row=4, column=0, padx=12, pady=(0, 4), sticky="ew")

        ctk.CTkLabel(booking_frame, text="Check In (YYYY-MM-DD)").grid(
            row=5, column=0, padx=12, pady=(4, 2), sticky="w"
        )

        ctk.CTkEntry(
            booking_frame,
            textvariable=self.check_in_var,
        ).grid(row=6, column=0, padx=12, pady=(0, 4), sticky="ew")

        ctk.CTkLabel(booking_frame, text="Resort").grid(
            row=7, column=0, padx=12, pady=(4, 2), sticky="w"
        )

        self.resort_menu = ctk.CTkOptionMenu(
            booking_frame,
            variable=self.selected_resort_var,
            values=self.resort_names if self.resort_names else ["No resort"],
            command=self.update_price_from_selection,
        )
        self.resort_menu.grid(row=8, column=0, padx=12, pady=(0, 4), sticky="ew")

        ctk.CTkLabel(booking_frame, text="Price").grid(
            row=9, column=0, padx=12, pady=(4, 2), sticky="w"
        )

        ctk.CTkEntry(
            booking_frame,
            textvariable=self.price_var,
            state="readonly",
        ).grid(row=10, column=0, padx=12, pady=(0, 4), sticky="ew")

        ctk.CTkButton(
            booking_frame,
            text="Book Resort",
            command=self.book_resort,
        ).grid(row=11, column=0, padx=12, pady=(8, 12), sticky="ew")

        bottom_frame = ctk.CTkFrame(self, corner_radius=14)
        bottom_frame.grid(row=2, column=0, padx=16, pady=(8, 16), sticky="nsew")
        bottom_frame.grid_propagate(False)
        bottom_frame.grid_columnconfigure(0, weight=1)
        bottom_frame.grid_columnconfigure(1, weight=2)
        bottom_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            bottom_frame,
            text="Resort Price and Order History",
            font=("Segoe UI", 16, "bold"),
        ).grid(row=0, column=0, columnspan=2, padx=12, pady=(12, 6), sticky="w")

        price_frame = ctk.CTkFrame(bottom_frame)
        price_frame.grid(row=1, column=0, padx=(12, 6), pady=(0, 12), sticky="nsew")
        price_frame.grid_columnconfigure(0, weight=1)
        price_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            price_frame,
            text="Resort Price List",
            font=("Segoe UI", 14, "bold"),
        ).grid(row=0, column=0, padx=8, pady=(8, 6), sticky="w")

        self.price_table = ttk.Treeview(
            price_frame,
            columns=("resort", "location", "price"),
            show="headings",
            height=7,
        )
        self.price_table.heading("resort", text="Resort")
        self.price_table.heading("location", text="Location")
        self.price_table.heading("price", text="Price")
        self.price_table.column("resort", width=120, anchor="w")
        self.price_table.column("location", width=170, anchor="w")
        self.price_table.column("price", width=120, anchor="e")

        price_scroll = ttk.Scrollbar(
            price_frame, orient="vertical", command=self.price_table.yview
        )
        self.price_table.configure(yscrollcommand=price_scroll.set)

        self.price_table.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=(0, 8))
        price_scroll.grid(row=1, column=1, sticky="ns", pady=(0, 8), padx=(0, 8))

        history_frame = ctk.CTkFrame(bottom_frame)
        history_frame.grid(row=1, column=1, padx=(6, 12), pady=(0, 12), sticky="nsew")
        history_frame.grid_columnconfigure(0, weight=1)
        history_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            history_frame,
            text="Order History",
            font=("Segoe UI", 14, "bold"),
        ).grid(row=0, column=0, padx=8, pady=(8, 6), sticky="w")

        self.history_table = ttk.Treeview(
            history_frame,
            columns=("guest", "phone", "resort", "price", "check_in"),
            show="headings",
            height=7,
        )
        self.history_table.heading("guest", text="Guest")
        self.history_table.heading("phone", text="Phone")
        self.history_table.heading("resort", text="Resort")
        self.history_table.heading("price", text="Price")
        self.history_table.heading("check_in", text="Check In")
        self.history_table.column("guest", width=130, anchor="w")
        self.history_table.column("phone", width=140, anchor="w")
        self.history_table.column("resort", width=100, anchor="w")
        self.history_table.column("price", width=100, anchor="e")
        self.history_table.column("check_in", width=120, anchor="w")

        history_scroll = ttk.Scrollbar(
            history_frame, orient="vertical", command=self.history_table.yview
        )
        self.history_table.configure(yscrollcommand=history_scroll.set)

        self.history_table.grid(
            row=1, column=0, sticky="nsew", padx=(8, 0), pady=(0, 8)
        )
        history_scroll.grid(row=1, column=1, sticky="ns", pady=(0, 8), padx=(0, 8))

    def populate_price_table(self):
        for item_id in self.price_table.get_children():
            self.price_table.delete(item_id)

        for resort in self.sorted_resorts:
            name = resort.get("name", "")
            location = resort.get("location", "")
            price = float(resort.get("price", 0.0))
            self.price_table.insert(
                "", "end", values=(name, location, f"BDT {price:,.0f}")
            )

    def insert_history_row(self, booking, newest_first=False):
        position = 0 if newest_first else "end"
        check_in = booking.get("check_in", "")

        if not check_in:
            booked_at = booking.get("booked_at", "")
            check_in = booked_at.split(" ")[0] if booked_at else ""

        self.history_table.insert(
            "",
            position,
            values=(
                booking.get("guest_name", ""),
                booking.get("phone", ""),
                booking.get("resort", ""),
                f"BDT {float(booking.get('price', 0.0)):,.0f}",
                check_in,
            ),
        )

    def populate_history_table(self):
        for item_id in self.history_table.get_children():
            self.history_table.delete(item_id)

        for booking in reversed(load_bookings()):
            self.insert_history_row(booking, newest_first=False)

    def update_price_from_selection(self, selected_name=None):
        resort_name = (selected_name or self.selected_resort_var.get()).strip()
        resort = self.resort_lookup.get(resort_name)

        if not resort:
            self.price_var.set("")
            return

        try:
            price = float(resort.get("price", 0.0))
        except (TypeError, ValueError):
            price = 0.0

        self.price_var.set(f"BDT {price:,.0f}")

    def find_nearest_resort(self):
        start_point = self.current_location_var.get().strip()

        if not start_point or start_point not in self.graph:
            messagebox.showwarning("Missing Location", "Please select a valid location.")
            return

        distances, previous_nodes = dijkstra(self.graph, start_point)

        nearest_resort = None
        nearest_distance = float("inf")

        for resort in self.resorts:
            location = resort.get("location")
            distance = distances.get(location, float("inf"))

            if distance < nearest_distance:
                nearest_distance = distance
                nearest_resort = resort

        if nearest_resort is None or nearest_distance == float("inf"):
            self.nearest_result_var.set("No reachable resort found from this location.")
            return

        path = reconstruct_path(
            previous_nodes, start_point, nearest_resort.get("location", "")
        )
        path_text = " -> ".join(path) if path else "Path unavailable"

        resort_name = nearest_resort.get("name", "N/A")
        resort_price = float(nearest_resort.get("price", 0.0))

        self.nearest_result_var.set(
            f"Nearest: {resort_name}\n"
            f"Path: {path_text}\n"
            f"Distance: {nearest_distance:.1f} km\n"
            f"Price: BDT {resort_price:,.0f}"
        )

        self.selected_resort_var.set(resort_name)
        self.update_price_from_selection(resort_name)

    @staticmethod
    def is_phone_valid(phone_text):
        allowed_chars = set("0123456789+ -")
        digit_count = sum(char.isdigit() for char in phone_text)

        return (
            7 <= digit_count <= 15
            and phone_text.strip() != ""
            and all(char in allowed_chars for char in phone_text)
        )

    def book_resort(self):
        guest_name = self.guest_name_var.get().strip()
        phone = self.phone_var.get().strip()
        check_in = self.check_in_var.get().strip()
        resort_name = self.selected_resort_var.get().strip()

        if not guest_name:
            messagebox.showwarning("Missing Guest Name", "Please enter guest name.")
            return

        if not self.is_phone_valid(phone):
            messagebox.showwarning("Invalid Phone", "Please enter a valid phone number.")
            return

        if not check_in:
            messagebox.showwarning("Missing Check In", "Please enter check in date.")
            return

        try:
            datetime.strptime(check_in, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning(
                "Invalid Check In", "Use check in format YYYY-MM-DD."
            )
            return

        resort = self.resort_lookup.get(resort_name)

        if not resort:
            messagebox.showwarning("Missing Resort", "Please select a resort.")
            return

        price = float(resort.get("price", 0.0))
        now = datetime.now()

        booking = {
            "booking_id": now.strftime("BKG-%Y%m%d-%H%M%S-%f"),
            "guest_name": guest_name,
            "phone": phone,
            "resort": resort_name,
            "price": price,
            "check_in": check_in,
        }

        append_booking(booking)
        self.insert_history_row(booking, newest_first=True)

        messagebox.showinfo(
            "Booking Saved",
            f"Booked: {resort_name}\n"
            f"Guest: {guest_name}\n"
            f"Check In: {check_in}\n"
            f"Price: BDT {price:,.0f}",
        )

        self.guest_name_var.set("")
        self.phone_var.set("")
        self.check_in_var.set("")


def main():
    app = ResortBookingApp()
    app.mainloop()


if __name__ == "__main__":
    main()
