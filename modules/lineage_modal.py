import tkinter as tk
import customtkinter as ctk
from database import db_manager
from modules import theme

class GoatDetailModal(ctk.CTkToplevel):
    def __init__(self, master, tag_number):
        super().__init__(master)
        self.title(f"Lineage & Details: {tag_number}")
        self.geometry("900x700")
        self.minsize(800, 600)
        self.grab_set()  # Make modal

        self.tag_number = tag_number
        self.data = db_manager.get_goat_lineage(tag_number)

        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        if not self.data or not self.data.get("goat"):
            ctk.CTkLabel(self, text="Record not found!").pack(pady=20)
            return

        self._build_header()
        self._build_stats()
        self._build_graph()

    def _build_header(self):
        header_frame = ctk.CTkFrame(self, fg_color=theme.c("surface"), corner_radius=12)
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        
        goat = self.data["goat"]
        age = db_manager.calculate_age(goat["dob"])
        
        title = ctk.CTkLabel(header_frame, text=f"🐐 {goat['tag_number']}", font=theme.get_font("h2"))
        title.grid(row=0, column=0, sticky="w", padx=20, pady=(20, 5))

        details = f"Breed: {goat['breed']}  •  Gender: {goat['gender']}  •  Age: {age}\n" \
                  f"DOB: {goat['dob'] or 'N/A'}  •  Color: {goat['color'] or 'N/A'}  •  Horns: {goat['has_horns']}  •  Status: {goat['status']}"
        
        subtitle = ctk.CTkLabel(header_frame, text=details, font=theme.get_font("body"), text_color=theme.c("text_muted"), justify="left")
        subtitle.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 20))

    def _build_stats(self):
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        
        kids_count = len(self.data["children"])
        grandkids_count = len(self.data["grandchildren"])

        def make_stat_box(parent, title, value):
            box = ctk.CTkFrame(parent, fg_color=theme.c("surface_alt"), corner_radius=8)
            ctk.CTkLabel(box, text=title, font=theme.get_font("caption"), text_color=theme.c("text_muted")).pack(pady=(10, 0))
            ctk.CTkLabel(box, text=str(value), font=theme.get_font("h2"), text_color=theme.c("primary")).pack(pady=(0, 10))
            return box

        stats_frame.grid_columnconfigure((0, 1), weight=1)
        make_stat_box(stats_frame, "Total Kids (Bache)", kids_count).grid(row=0, column=0, sticky="ew", padx=(0, 10))
        make_stat_box(stats_frame, "Total Grandkids (Pote/Nawase)", grandkids_count).grid(row=0, column=1, sticky="ew", padx=(10, 0))

    def _build_graph(self):
        graph_container = ctk.CTkFrame(self, fg_color=theme.c("surface"), corner_radius=12)
        graph_container.grid(row=2, column=0, sticky="nsew", padx=20, pady=(10, 20))
        graph_container.grid_rowconfigure(0, weight=1)
        graph_container.grid_columnconfigure(0, weight=1)

        # Create Canvas and Scrollbars
        h_scroll = ctk.CTkScrollbar(graph_container, orientation="horizontal")
        h_scroll.grid(row=1, column=0, sticky="ew", padx=2)
        v_scroll = ctk.CTkScrollbar(graph_container, orientation="vertical")
        v_scroll.grid(row=0, column=1, sticky="ns", pady=2)

        bg_color = self._apply_appearance_mode(theme.c("surface"))
        self.canvas = tk.Canvas(graph_container, bg=bg_color, highlightthickness=0,
                                xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        
        h_scroll.configure(command=self.canvas.xview)
        v_scroll.configure(command=self.canvas.yview)

        self._draw_family_tree()

    def _draw_family_tree(self):
        goat = self.data["goat"]
        children = self.data["children"]
        grandchildren = self.data["grandchildren"]

        # Node styling
        node_w, node_h = 120, 60
        y_space = 100
        x_space = 40

        y_parents = 50
        y_goat = y_parents + y_space
        y_children = y_goat + y_space
        y_grand = y_children + y_space

        positions = {}  # tag -> (x, y)

        # Calculate Total Width required for children block
        total_children_width = 0
        if children:
            for child in children:
                my_gk = [gk for gk in grandchildren if gk["mother_id"] == child["tag_number"] or gk["father_id"] == child["tag_number"]]
                num_gk = len(my_gk)
                child_width = max(1, num_gk) * (node_w + x_space)
                total_children_width += child_width + x_space
            total_children_width -= x_space
            
        # Center in the default 800px width area if small
        x_offset = max(50, (800 - total_children_width) / 2)
        child_x_positions = []

        if not children:
            target_x = 400
        else:
            for child in children:
                # Find grandkids for this child
                my_gk = [gk for gk in grandchildren if gk["mother_id"] == child["tag_number"] or gk["father_id"] == child["tag_number"]]
                num_gk = len(my_gk)
                
                child_width = max(1, num_gk) * (node_w + x_space)
                child_center_x = x_offset + child_width / 2
                
                positions[child["tag_number"]] = (child_center_x, y_children)
                child_x_positions.append(child_center_x)

                # Assign Grandchildren X
                gk_x_start = x_offset + (child_width - (num_gk * node_w + (num_gk - 1) * x_space)) / 2
                for i, gk in enumerate(my_gk):
                    gk_x = gk_x_start + i * (node_w + x_space) + node_w / 2
                    # Make tag unique in case a grandkid is somehow linked twice (rare but possible in inbreeding)
                    gk_id = f"GK_{gk['tag_number']}_{child['tag_number']}"
                    positions[gk_id] = (gk_x, y_grand)
                    
                    # Draw Line from Child to GK
                    self._draw_line(child_center_x, y_children + node_h, gk_x, y_grand)
                    self._draw_node(gk_x, y_grand, node_w, node_h, gk["tag_number"], gk["gender"], is_sub=True)

                x_offset += child_width + x_space

            target_x = sum(child_x_positions) / len(child_x_positions)

        # Draw Target Goat
        positions[goat["tag_number"]] = (target_x, y_goat)
        self._draw_node(target_x, y_goat, node_w, node_h, goat["tag_number"], goat["gender"], is_main=True)

        # Draw Lines to Children and draw Child Nodes
        for child in children:
            cx, cy = positions[child["tag_number"]]
            self._draw_line(target_x, y_goat + node_h, cx, cy)
            self._draw_node(cx, cy, node_w, node_h, child["tag_number"], child["gender"])

        # Draw Parents
        mother_tag = goat.get("mother_id")
        father_tag = goat.get("father_id")
        
        mx = target_x - 100
        fx = target_x + 100

        if mother_tag and mother_tag != "-":
            self._draw_node(mx, y_parents, node_w, node_h, mother_tag, "Female", is_parent=True)
            self._draw_line(mx, y_parents + node_h, target_x, y_goat)
        if father_tag and father_tag != "-":
            self._draw_node(fx, y_parents, node_w, node_h, father_tag, "Male", is_parent=True)
            self._draw_line(fx, y_parents + node_h, target_x, y_goat)

        # Set Canvas scroll region
        self.canvas.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _draw_node(self, cx, cy, w, h, text, gender, is_main=False, is_parent=False, is_sub=False):
        x1, y1 = cx - w/2, cy
        x2, y2 = cx + w/2, cy + h

        # Colors based on gender and role
        if is_main:
            bg = self._apply_appearance_mode(theme.c("primary"))
            fg = "white"
        elif is_parent:
            bg = self._apply_appearance_mode(theme.c("surface_alt"))
            fg = self._apply_appearance_mode(theme.c("text"))
        else:
            bg = self._apply_appearance_mode(theme.c("bg"))
            fg = self._apply_appearance_mode(theme.c("text"))
            
        outline = self._apply_appearance_mode(theme.c("accent")) if gender == "Female" else self._apply_appearance_mode(theme.c("primary_hover"))

        self.canvas.create_rectangle(x1, y1, x2, y2, fill=bg, outline=outline, width=2, tags="node")
        
        font = theme.font(12, "bold") if is_main else theme.font(10)
        self.canvas.create_text(cx, cy + h/2, text=text, fill=fg, font=font, tags="node")
        
        # Gender Icon
        icon = "F ♀" if gender == "Female" else "M ♂"
        self.canvas.create_text(x1 + 25, cy + 15, text=icon, fill=outline, font=theme.font(12, "bold"), tags="node")

    def _draw_line(self, x1, y1, x2, y2):
        color = self._apply_appearance_mode(theme.c("border"))
        self.canvas.create_line(x1, y1, x2, y2, fill=color, width=2, arrow=tk.LAST, tags="line")
