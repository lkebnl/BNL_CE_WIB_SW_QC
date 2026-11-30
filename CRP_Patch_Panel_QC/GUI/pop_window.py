
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

def show_image_popup(
    title="Image Viewer",
    image_path=None,
    image_scale=1.0,
):
    """
    Display a fullscreen popup showing an image.
    Press ESC to exit fullscreen or click 'Close' to quit.

    image_scale: optional float (typically 0 < x <= 1) applied as a final
    multiplier to the auto-fit image size. Use values less than 1.0 (e.g.
    0.7 or 0.5) when an image looks too zoomed inside the fullscreen
    popup — the image will be rendered smaller, leaving margin around it
    and keeping the Confirm button reliably reachable. Default 1.0
    preserves the previous fit-to-screen behavior.
    """

    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)

    def close_window():
        root.destroy()

    # === Initialize window ===
    root = tk.Tk()
    root.title(title)
    root.attributes('-fullscreen', True)
    root.bind("<Escape>", exit_fullscreen)

    # === Screen size ===
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    # === Calculate responsive sizes based on screen dimensions ===
    # Base reference: 1920x1080 screen
    scale_factor = min(screen_width / 1920, screen_height / 1080)

    # Padding values (scaled with minimums)
    pad_main = max(10, int(20 * scale_factor))
    pad_button = max(20, int(40 * scale_factor))

    # Font size for error message (scaled)
    font_size_error = max(16, int(24 * scale_factor))

    # === Main frame ===
    main_frame = ttk.Frame(root, padding=pad_main)
    main_frame.pack(fill="both", expand=True)

    # === Top Confirm Button ===
    ttk.Button(
        main_frame,
        text="Confirm",
        command=close_window
    ).pack(padx=pad_button, pady=pad_button)

    # === Image display ===
    if image_path:
        try:
            img = Image.open(image_path)

            # Fit image to screen (keeping aspect ratio)
            img_ratio = img.height / img.width
            margin = max(50, int(100 * scale_factor))
            target_width = screen_width - margin
            target_height = int(target_width * img_ratio)

            # If image too tall, scale by height instead
            bottom_margin = max(80, int(150 * scale_factor))
            if target_height > screen_height - bottom_margin:
                target_height = screen_height - bottom_margin
                target_width = int(target_height / img_ratio)

            # Apply optional caller-supplied scale (default 1.0 = unchanged)
            target_width = max(1, int(target_width * image_scale))
            target_height = max(1, int(target_height * image_scale))

            img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)

            image_label = ttk.Label(main_frame, image=photo)
            image_label.image = photo
            image_label.pack(expand=True)
        except Exception as e:
            print(f"Error loading image: {e}")
            ttk.Label(main_frame, text="Error loading image.", font=("Arial", font_size_error)).pack(expand=True)

    root.mainloop()

def show_visual_inspection_popup(
    title="Visual Inspection",
    image_path=None,
    image_scale=1.0,
):
    """
    Fullscreen popup showing the visual-inspection reference image plus a
    PASS / FAIL decision. Used before the QR/SN scan step so a board that
    fails visual inspection never proceeds to QC testing.

    On FAIL, a short reason is required (free text) before the dialog can
    be confirmed, so the failure record always carries a reason.

    Returns: {'passed': bool, 'fail_reason': str}
    """

    result = {'passed': None, 'fail_reason': ''}

    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)

    def on_pass():
        result['passed'] = True
        result['fail_reason'] = ''
        root.destroy()

    def show_fail_reason_entry():
        reason_frame.pack(fill='x', pady=(0, pad_medium))
        reason_entry.focus_set()

    def confirm_fail():
        reason = reason_entry.get().strip()
        if not reason:
            reason_hint.config(text="⚠ Please enter a reason for the failure", fg='#E74C3C')
            reason_entry.focus_set()
            return
        result['passed'] = False
        result['fail_reason'] = reason
        root.destroy()

    # === Initialize window ===
    root = tk.Tk()
    root.title(title)
    root.attributes('-fullscreen', True)
    root.bind("<Escape>", exit_fullscreen)
    root.configure(bg='#2C3E50')

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    scale_factor = min(screen_width / 1920, screen_height / 1080)

    font_size_medium = max(12, int(14 * scale_factor))
    font_size_large = max(16, int(20 * scale_factor))
    font_size_header = max(16, int(20 * scale_factor))

    pad_small = max(3, int(5 * scale_factor))
    pad_medium = max(5, int(10 * scale_factor))
    pad_large = max(10, int(20 * scale_factor))

    main_frame = tk.Frame(root, bg='#2C3E50', padx=pad_large, pady=pad_medium)
    main_frame.pack(fill="both", expand=True)

    header_frame = tk.Frame(main_frame, bg='#1A5276',
                            padx=pad_large, pady=max(8, int(12 * scale_factor)))
    header_frame.pack(fill='x', pady=(0, pad_medium))
    tk.Label(
        header_frame,
        text="🔍  " + title,
        font=("Arial", font_size_header, "bold"),
        fg='white', bg='#1A5276'
    ).pack()

    # === IMAGE ===
    img_container = tk.Frame(main_frame, bg='#2C3E50')
    img_container.pack(fill='both', expand=True)

    if image_path:
        try:
            img = Image.open(image_path)
            img_ratio = img.height / img.width
            margin = max(50, int(100 * scale_factor))
            target_width = screen_width - margin
            target_height = int(target_width * img_ratio)
            bottom_margin = max(220, int(260 * scale_factor))
            if target_height > screen_height - bottom_margin:
                target_height = screen_height - bottom_margin
                target_width = int(target_height / img_ratio)
            target_width = max(1, int(target_width * image_scale))
            target_height = max(1, int(target_height * image_scale))
            img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            img_lbl = tk.Label(img_container, image=photo, bg='#2C3E50')
            img_lbl.image = photo
            img_lbl.pack(expand=True)
        except Exception as img_err:
            print(f"Error loading image: {img_err}")

    # === FAIL REASON (hidden until FAIL is clicked) ===
    reason_frame = tk.Frame(main_frame, bg='#34495E', padx=pad_large,
                            pady=max(8, int(12 * scale_factor)))
    tk.Label(
        reason_frame, text="Reason for failure:",
        font=("Arial", font_size_medium), fg='white', bg='#34495E'
    ).pack(side='left', padx=(0, pad_small))
    reason_entry = tk.Entry(reason_frame, font=("Arial", font_size_medium), width=50, relief='sunken')
    reason_entry.pack(side='left', padx=(0, pad_small))
    reason_entry.bind('<Return>', lambda _evt: confirm_fail())
    reason_hint = tk.Label(
        reason_frame, text="", font=("Arial", font_size_medium - 1),
        fg='#E74C3C', bg='#34495E'
    )
    reason_hint.pack(side='left', padx=(pad_small, pad_small))
    tk.Button(
        reason_frame, text="Confirm FAIL", command=confirm_fail,
        font=("Arial", font_size_medium, "bold"),
        bg='#E74C3C', fg='white', relief='raised', cursor='hand2', takefocus=False
    ).pack(side='left')

    # === PASS / FAIL BUTTONS ===
    button_frame = tk.Frame(main_frame, bg='#2C3E50')
    button_frame.pack(fill='x', pady=(pad_medium, 0))
    tk.Button(
        button_frame,
        text="✓ PASS — Board looks good",
        command=on_pass,
        font=("Arial", font_size_large, "bold"),
        bg='#4CAF50', fg='white',
        padx=max(20, int(40 * scale_factor)),
        pady=max(8, int(14 * scale_factor)),
        relief='raised', cursor='hand2', takefocus=False
    ).pack(side='left', expand=True, fill='x', padx=(0, pad_small))
    tk.Button(
        button_frame,
        text="✗ FAIL — Board has a visible defect",
        command=show_fail_reason_entry,
        font=("Arial", font_size_large, "bold"),
        bg='#E74C3C', fg='white',
        padx=max(20, int(40 * scale_factor)),
        pady=max(8, int(14 * scale_factor)),
        relief='raised', cursor='hand2', takefocus=False
    ).pack(side='left', expand=True, fill='x', padx=(pad_small, 0))

    root.mainloop()
    return result


def show_checkbox_popup(
    options,
    title="Select Options",
    image_path=None
):
    selected_options = []

    def toggle_all():
        state = select_all_var.get()
        for var in checkbox_vars:
            var.set(state)

    def on_submit():
        nonlocal selected_options
        selected_options = [
            options[i] for i, var in enumerate(checkbox_vars) if var.get()
        ]
        root.destroy()

    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)

    # === Initialize window ===
    root = tk.Tk()
    root.title(title)
    root.attributes('-fullscreen', True)
    root.bind("<Escape>", exit_fullscreen)

    # === Screen size ===
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    # === Calculate responsive sizes based on screen dimensions ===
    # Base reference: 1920x1080 screen
    scale_factor = min(screen_width / 1920, screen_height / 1080)

    # Font size (scaled with minimum)
    font_size = max(16, int(24 * scale_factor))
    font_style = ("Arial", font_size)

    # Padding values (scaled)
    pad_main = max(10, int(20 * scale_factor))
    pad_small = max(2, int(4 * scale_factor))
    pad_medium = max(5, int(10 * scale_factor))
    pad_large = max(10, int(20 * scale_factor))

    # === Main frame ===
    main_frame = ttk.Frame(root, padding=pad_main)
    main_frame.pack(fill="both", expand=True)

    # Grid configuration: left (fixed), right (stretch)
    main_frame.columnconfigure(0, weight=0)
    main_frame.columnconfigure(1, weight=1)
    main_frame.rowconfigure(0, weight=1)

    # === LEFT COLUMN: Width based on screen size ===
    # Scale character width estimate with font size
    char_width_px = max(8, int(12 * scale_factor))
    target_width = max(300, int(40 * char_width_px))  # Minimum 300px width

    checkbox_frame = ttk.Frame(main_frame, width=target_width)
    checkbox_frame.grid(row=0, column=0, sticky="nsw", padx=(0, pad_large))
    checkbox_frame.grid_rowconfigure(99, weight=1)
    checkbox_frame.grid_propagate(False)

    # "Select All"
    select_all_var = tk.BooleanVar()
    tk.Checkbutton(
        checkbox_frame,
        text="{}".format(title),
        variable=select_all_var,
        command=toggle_all,
        font=font_style
    ).grid(row=0, column=0, sticky="w", pady=(0, pad_medium))

    # Checkboxes with auto-wrapping labels
    checkbox_vars = []
    for i, opt in enumerate(options, start=1):
        var = tk.BooleanVar()
        tk.Checkbutton(
            checkbox_frame,
            text=opt,
            variable=var,
            font=font_style,
            wraplength=target_width - max(20, int(40 * scale_factor)),  # wrap to fit inside column
            justify="left"
        ).grid(row=i, column=0, sticky="w", pady=pad_small)
        checkbox_vars.append(var)

    # Submit button at bottom-left
    tk.Button(
        checkbox_frame,
        text="Submit",
        command=on_submit,
        font=font_style
    ).grid(row=99, column=0, sticky="sw", pady=(pad_large, 0))

    # === RIGHT COLUMN: Image ===
    if image_path:
        try:
            img = Image.open(image_path)

            # Set width to 2/3 of screen, minus padding (scaled)
            img_width = int((screen_width * 2 / 3) - max(50, int(100 * scale_factor)))
            img_ratio = img.height / img.width
            img_height = int(img_width * img_ratio)

            # Clamp if too tall
            max_img_height = screen_height - max(50, int(100 * scale_factor))
            if img_height > max_img_height:
                img_height = max_img_height
                img_width = int(img_height / img_ratio)

            img = img.resize((img_width, img_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)

            image_label = ttk.Label(main_frame, image=photo)
            image_label.image = photo
            image_label.grid(row=0, column=1, sticky="nsew", padx=max(20, int(40 * scale_factor)))
        except Exception as e:
            print(f"Error loading image: {e}")

    root.mainloop()
    return selected_options


def show_disassembly_validation_popup(
    title="Disassembly Validation",
    image_path=None,
    test_passed=True,
    slot_name="",
    original_ids=None
):

    if original_ids is None:
        original_ids = {'femb_sn': '', 'ce_box_sn': '', 'cover_last4': '', 'hwdb_qr': ''}

    validation_results = {
        'femb_sn': {'scanned': '', 'match': False},
        'ce_box_sn': {'scanned': '', 'match': False},
        'cover_last4': {'scanned': '', 'match': False},
        'hwdb_qr': {'scanned': '', 'match': False},
        'all_valid': False
    }

    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)

    def check_match(entry_widget, label_widget, original_value, key):
        """Check if scanned value matches original and update colors"""
        scanned = entry_widget.get().strip()
        validation_results[key]['scanned'] = scanned

        if scanned == original_value and scanned != '':
            validation_results[key]['match'] = True
            entry_widget.config(bg='#90EE90')  # Light green
            label_widget.config(bg='#90EE90')
        elif scanned != '':
            validation_results[key]['match'] = False
            entry_widget.config(bg='#FFB6C1')  # Light red
            label_widget.config(bg='#FFB6C1')
        else:
            validation_results[key]['match'] = False
            entry_widget.config(bg='white')
            label_widget.config(bg='#f0f0f0')

        # Check if all are valid
        check_all_valid()

    def check_all_valid():
        """Check if all IDs match and update submit button"""
        all_match = all(validation_results[k]['match'] for k in ['femb_sn', 'ce_box_sn', 'cover_last4', 'hwdb_qr'])
        validation_results['all_valid'] = all_match
        if all_match:
            submit_btn.config(state='normal', bg='#4CAF50', fg='white', text="✓ Confirm & Continue")
            error_label.config(text="")
        else:
            submit_btn.config(state='normal', bg='#FF9800', fg='white', text="Confirm & Continue")

    def on_submit():
        """Only allow submit if all IDs match"""
        all_match = all(validation_results[k]['match'] for k in ['femb_sn', 'ce_box_sn', 'cover_last4', 'hwdb_qr'])
        validation_results['all_valid'] = all_match
        if all_match:
            root.destroy()
        else:
            # Show error message and stay on popup
            error_label.config(text="⚠ All IDs must match before continuing! Please check and re-scan.", fg='#E74C3C')
            # Highlight mismatched fields
            for key in ['femb_sn', 'ce_box_sn', 'cover_last4', 'hwdb_qr']:
                if not validation_results[key]['match']:
                    entries[key].focus_set()
                    break

    # === Initialize window ===
    root = tk.Tk()
    root.title(title)
    root.attributes('-fullscreen', True)
    root.bind("<Escape>", exit_fullscreen)
    root.configure(bg='#2C3E50')

    # === Screen size ===
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    # === Calculate responsive sizes based on screen dimensions ===
    # Base reference: 1920x1080 screen
    scale_factor = min(screen_width / 1920, screen_height / 1080)

    # Font sizes (scaled with minimum values)
    font_size_small = max(10, int(12 * scale_factor))
    font_size_medium = max(12, int(14 * scale_factor))
    font_size_large = max(14, int(16 * scale_factor))
    font_size_header = max(16, int(20 * scale_factor))
    font_size_banner = max(20, int(28 * scale_factor))
    font_size_error = max(11, int(14 * scale_factor))

    # Column widths (in characters, scaled)
    col_component_width = max(10, int(15 * scale_factor))
    col_id_width = max(25, int(45 * scale_factor))  # Reduced from 75 for better fit
    col_status_width = max(6, int(8 * scale_factor))

    # Padding values (scaled)
    pad_small = max(3, int(5 * scale_factor))
    pad_medium = max(5, int(10 * scale_factor))
    pad_large = max(10, int(20 * scale_factor))

    # === Main frame ===
    main_frame = tk.Frame(root, bg='#2C3E50', padx=pad_large, pady=pad_medium)
    main_frame.pack(fill="both", expand=True)

    # === SUBMIT BUTTON (pack FIRST to reserve space at bottom-right) ===
    button_frame = tk.Frame(main_frame, bg='#2C3E50')
    button_frame.pack(side='bottom', fill='x', pady=pad_medium)

    # Error label for validation feedback (left side)
    error_label = tk.Label(
        button_frame,
        text="",
        font=("Arial", font_size_error, "bold"),
        fg='#E74C3C',
        bg='#2C3E50'
    )
    error_label.pack(side='left', padx=(pad_large, 0))

    # Submit button (right side)
    submit_btn = tk.Button(
        button_frame,
        text="Confirm & Continue",
        command=on_submit,
        font=("Arial", font_size_large, "bold"),
        bg='#FF9800',
        fg='white',
        padx=max(15, int(30 * scale_factor)),
        pady=max(5, int(10 * scale_factor)),
        relief='raised',
        cursor='hand2'
    )
    submit_btn.pack(side='right', padx=(0, pad_large * 2), pady=pad_medium)

    # === TEST RESULT BANNER ===
    result_frame = tk.Frame(main_frame, padx=pad_large, pady=max(8, int(15 * scale_factor)))
    if test_passed:
        result_frame.configure(bg='#27AE60')  # Green
        result_text = f"✓ {slot_name} SLOT - TEST RESULT: PASS"
        result_color = '#27AE60'
    else:
        result_frame.configure(bg='#E74C3C')  # Red
        result_text = f"✗ {slot_name} SLOT - TEST RESULT: FAIL"
        result_color = '#E74C3C'
    result_frame.pack(fill='x', pady=(0, pad_medium))

    result_label = tk.Label(
        result_frame,
        text=result_text,
        font=("Arial", font_size_banner, "bold"),
        fg='white',
        bg=result_color
    )
    result_label.pack()

    # === ID VERIFICATION SECTION ===
    verify_frame = tk.Frame(main_frame, bg='#34495E', padx=pad_large, pady=max(8, int(15 * scale_factor)))
    verify_frame.pack(fill='both', expand=True, pady=(0, pad_medium))

    # Header
    header_label = tk.Label(
        verify_frame,
        text="📋 ID Verification - Scan to Confirm",
        font=("Arial", font_size_header, "bold"),
        fg='white',
        bg='#34495E'
    )
    header_label.pack(pady=(0, pad_medium))

    # Grid for ID verification
    grid_frame = tk.Frame(verify_frame, bg='#34495E')
    grid_frame.pack(fill='x', expand=True)

    # Configure grid columns to expand proportionally
    grid_frame.columnconfigure(0, weight=1)  # Component
    grid_frame.columnconfigure(1, weight=3)  # Original ID
    grid_frame.columnconfigure(2, weight=3)  # Scan/Enter ID
    grid_frame.columnconfigure(3, weight=1)  # Status

    # Column headers
    tk.Label(grid_frame, text="Component", font=("Arial", font_size_medium, "bold"), fg='#BDC3C7', bg='#34495E', width=col_component_width).grid(row=0, column=0, padx=pad_small, pady=pad_small, sticky='ew')
    tk.Label(grid_frame, text="Original ID", font=("Arial", font_size_medium, "bold"), fg='#BDC3C7', bg='#34495E', width=col_id_width).grid(row=0, column=1, padx=pad_small, pady=pad_small, sticky='ew')
    tk.Label(grid_frame, text="Scan/Enter ID", font=("Arial", font_size_medium, "bold"), fg='#BDC3C7', bg='#34495E', width=col_id_width).grid(row=0, column=2, padx=pad_small, pady=pad_small, sticky='ew')
    tk.Label(grid_frame, text="Status", font=("Arial", font_size_medium, "bold"), fg='#BDC3C7', bg='#34495E', width=col_status_width).grid(row=0, column=3, padx=pad_small, pady=pad_small, sticky='ew')

    # ID fields configuration
    id_fields = [
        ('FEMB ID', 'femb_sn', original_ids.get('femb_sn', '')),
        ('CE Box SN', 'ce_box_sn', original_ids.get('ce_box_sn', '')),
        ('Cover (last 4)', 'cover_last4', original_ids.get('cover_last4', '')),
        ('Foam Box QR', 'hwdb_qr', original_ids.get('hwdb_qr', ''))
    ]

    entries = {}
    status_labels = {}

    row_pady = max(4, int(8 * scale_factor))

    for i, (label_text, key, orig_value) in enumerate(id_fields, start=1):
        # Component name
        tk.Label(
            grid_frame,
            text=label_text,
            font=("Arial", font_size_medium),
            fg='white',
            bg='#34495E',
            width=col_component_width,
            anchor='w'
        ).grid(row=i, column=0, padx=pad_small, pady=row_pady, sticky='w')

        # Original ID (left side)
        orig_label = tk.Label(
            grid_frame,
            text=orig_value,
            font=("Arial", font_size_medium, "bold"),
            fg='#2C3E50',
            bg='#f0f0f0',
            width=col_id_width,
            relief='sunken',
            padx=pad_medium
        )
        orig_label.grid(row=i, column=1, padx=pad_small, pady=row_pady, sticky='ew')

        # Scan input (right side)
        entry = tk.Entry(
            grid_frame,
            font=("Arial", font_size_medium),
            width=col_id_width,
            relief='sunken'
        )
        entry.grid(row=i, column=2, padx=pad_small, pady=row_pady, sticky='ew')
        entries[key] = entry

        # Status label
        status_label = tk.Label(
            grid_frame,
            text="⏳",
            font=("Arial", font_size_medium),
            fg='white',
            bg='#34495E',
            width=col_status_width
        )
        status_label.grid(row=i, column=3, padx=pad_small, pady=row_pady, sticky='ew')
        status_labels[key] = status_label

        # Bind entry to check on change
        def make_check_handler(e, ol, ov, k, sl):
            def handler(event=None):
                scanned = e.get().strip()
                validation_results[k]['scanned'] = scanned
                # Normalize '/' to '_' for comparison (handle different scan formats)
                scanned_normalized = scanned.replace('/', '_')
                ov_normalized = ov.replace('/', '_')
                if scanned_normalized == ov_normalized and scanned != '':
                    validation_results[k]['match'] = True
                    e.config(bg='#90EE90')
                    ol.config(bg='#90EE90')
                    sl.config(text="✓", fg='#27AE60')
                elif scanned != '':
                    validation_results[k]['match'] = False
                    e.config(bg='#FFB6C1')
                    ol.config(bg='#FFB6C1')
                    sl.config(text="✗", fg='#E74C3C')
                else:
                    validation_results[k]['match'] = False
                    e.config(bg='white')
                    ol.config(bg='#f0f0f0')
                    sl.config(text="⏳", fg='white')
                check_all_valid()
            return handler

        handler = make_check_handler(entry, orig_label, orig_value, key, status_label)
        entry.bind('<KeyRelease>', handler)
        entry.bind('<FocusOut>', handler)

    # Bind Return on each entry to advance focus to the next (scanner sends Enter after scan)
    entry_order = [entries[key] for _, key, _ in id_fields]
    for i, entry in enumerate(entry_order[:-1]):
        next_entry = entry_order[i + 1]
        entry.bind('<Return>', lambda _evt, ne=next_entry: ne.focus_set())

    # === BOTTOM: Image display ===
    if image_path:
        try:
            img = Image.open(image_path)

            # Scale image to fit lower portion - use less height on smaller screens
            img_ratio = img.height / img.width
            img_height_ratio = 0.45 if screen_height < 900 else 0.55 if screen_height < 1200 else 0.65
            target_height = int(screen_height * img_height_ratio)
            target_width = int(target_height / img_ratio)

            # Limit width
            max_img_width = screen_width - pad_large * 4
            if target_width > max_img_width:
                target_width = max_img_width
                target_height = int(target_width * img_ratio)

            img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)

            image_label = tk.Label(main_frame, image=photo, bg='#2C3E50')
            image_label.image = photo
            image_label.pack(pady=(0, pad_small))
        except Exception as img_err:
            print(f"Error loading image: {img_err}")

    # Focus on first entry
    entries['femb_sn'].focus_set()

    root.mainloop()
    return validation_results


def show_assembly_scan_popup(
    slot_name="BOTTOM",
    image_path=None,
    image_scale=1.0,
):
    """
    Combined pre-assembly popup: collects HWDB QR, CE Box SN, Cover Last 4,
    and double-scanned FEMB ID with live validation in a single fullscreen form.
    Returns dict: {'hwdb_qr', 'ce_box_sn', 'cover_last4', 'femb_id'}

    image_scale: optional float (typically 0 < x <= 1) applied as a final
    multiplier to the auto-fit image size. Use values less than 1.0 (e.g.
    0.7 or 0.5) when the image looks too zoomed inside the fullscreen popup.
    Default 1.0 preserves the original fit-to-remaining-space behavior.
    """

    _VALID_FEMB_BOARDS = [
        'IO-1865-1J', 'IO-1865-1K', 'IO-1865-1L', 'IO-1865-1G',
        'IO-1826-1J', 'IO-1826-1K', 'IO-1826-1G',
        'IO-1865-1D', 'IO-1865-1E', 'IO-1865-1I', 'IO-1865-1H',
        'IO-1826-1D', 'IO-1826-1E', 'IO-1826-1I', 'IO-1826-1H',
        'IO-1865-1M', 'IO-1865-1N', 'IO-1865-1O', 'IO-1865-1P',
        'IO-1826-1M', 'IO-1826-1N', 'IO-1826-1O', 'IO-1826-1P',
        'IO-1865-1Q', 'IO-1865-1R', 'IO-1865-1S', 'IO-1865-1T',
        'IO-1826-1Q', 'IO-1826-1R', 'IO-1826-1S', 'IO-1826-1T',
    ]

    def _is_valid_femb_id(femb_id):
        normalized = femb_id.replace('0', 'O')
        if 'BNL' not in normalized or 'FEMB' not in normalized:
            return False
        return any(board in normalized for board in _VALID_FEMB_BOARDS)

    result = {'hwdb_qr': None, 'ce_box_sn': None, 'cover_last4': None, 'femb_id': None}
    field_valid = {
        'hwdb_qr': False, 'ce_box_sn': False,
        'cover_last4': False, 'femb_id_1': False, 'femb_id_2': False
    }

    hints = {
        'hwdb_qr':    "Must contain 'https://'",
        'ce_box_sn':  "Must start with 'VD-' or 'HD-'",
        'cover_last4':"Must be exactly 4 digits",
        'femb_id_1':  "Must contain 'BNL', 'FEMB', and valid board type",
        'femb_id_2':  "Must match scan 1 and be a valid FEMB ID",
    }

    entries = {}
    status_labels = {}
    hint_labels = {}

    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)

    def _set_status(key, state):
        e = entries[key]
        sl = status_labels[key]
        hl = hint_labels[key]
        if state == 'ok':
            e.config(bg='#90EE90')
            sl.config(text="✓", fg='#27AE60')
            hl.config(text="")
        elif state == 'mismatch':
            e.config(bg='#FFB6C1')
            sl.config(text="✗", fg='#E74C3C')
            hl.config(text="Does not match scan 1!")
        elif state == 'fail':
            e.config(bg='#FFB6C1')
            sl.config(text="✗", fg='#E74C3C')
            hl.config(text=hints[key])
        else:  # pending
            e.config(bg='white')
            sl.config(text="⏳", fg='white')
            hl.config(text="")

    def check_all_valid():
        if all(field_valid.values()):
            submit_btn.config(bg='#4CAF50', text="✓ Confirm & Continue")
            error_label.config(text="")
        else:
            submit_btn.config(bg='#FF9800', text="Confirm & Continue")

    def validate_hwdb_qr(event=None):
        v = entries['hwdb_qr'].get().strip()
        ok = bool(v) and 'https://' in v
        field_valid['hwdb_qr'] = ok
        _set_status('hwdb_qr', 'ok' if ok else ('fail' if v else 'pending'))
        check_all_valid()

    def validate_ce_box(event=None):
        v = entries['ce_box_sn'].get().strip()
        ok = v.startswith('VD-') or v.startswith('HD-')
        field_valid['ce_box_sn'] = ok
        _set_status('ce_box_sn', 'ok' if ok else ('fail' if v else 'pending'))
        check_all_valid()

    def validate_cover(event=None):
        v = entries['cover_last4'].get().strip()
        ok = len(v) == 4 and v.isdigit()
        field_valid['cover_last4'] = ok
        _set_status('cover_last4', 'ok' if ok else ('fail' if v else 'pending'))
        check_all_valid()

    def validate_femb1(event=None):
        v = entries['femb_id_1'].get().strip()
        ok = _is_valid_femb_id(v) if v else False
        field_valid['femb_id_1'] = ok
        _set_status('femb_id_1', 'ok' if ok else ('fail' if v else 'pending'))
        validate_femb2()

    def validate_femb2(event=None):
        v1 = entries['femb_id_1'].get().strip()
        v2 = entries['femb_id_2'].get().strip()
        if not v2:
            field_valid['femb_id_2'] = False
            _set_status('femb_id_2', 'pending')
        elif _is_valid_femb_id(v2) and v2 == v1:
            field_valid['femb_id_2'] = True
            _set_status('femb_id_2', 'ok')
        elif _is_valid_femb_id(v2):
            field_valid['femb_id_2'] = False
            _set_status('femb_id_2', 'mismatch')
        else:
            field_valid['femb_id_2'] = False
            _set_status('femb_id_2', 'fail')
        check_all_valid()

    def on_submit():
        if all(field_valid.values()):
            result['hwdb_qr']    = entries['hwdb_qr'].get().strip()
            result['ce_box_sn']  = entries['ce_box_sn'].get().strip()
            result['cover_last4']= entries['cover_last4'].get().strip()
            result['femb_id']    = entries['femb_id_2'].get().strip()
            root.destroy()
        else:
            error_label.config(text="⚠ All fields must be valid before continuing!", fg='#E74C3C')
            for key in ['hwdb_qr', 'ce_box_sn', 'cover_last4', 'femb_id_1', 'femb_id_2']:
                if not field_valid[key]:
                    entries[key].focus_set()
                    break

    # === Initialize window ===
    root = tk.Tk()
    root.title(f"{slot_name} Slot - Pre-Assembly Scan")
    root.attributes('-fullscreen', True)
    root.bind("<Escape>", exit_fullscreen)
    root.configure(bg='#2C3E50')

    screen_width  = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    scale_factor  = min(screen_width / 1920, screen_height / 1080)

    font_size_medium = max(12, int(14 * scale_factor))
    font_size_large  = max(14, int(16 * scale_factor))
    font_size_header = max(16, int(20 * scale_factor))
    font_size_error  = max(11, int(14 * scale_factor))

    col_label_width  = max(16, int(20 * scale_factor))
    col_entry_width  = max(30, int(50 * scale_factor))
    col_status_width = max(4,  int(6  * scale_factor))

    pad_small  = max(3,  int(5  * scale_factor))
    pad_medium = max(5,  int(10 * scale_factor))
    pad_large  = max(10, int(20 * scale_factor))
    row_pady   = max(4,  int(8  * scale_factor))

    # === Main frame ===
    main_frame = tk.Frame(root, bg='#2C3E50', padx=pad_large, pady=pad_medium)
    main_frame.pack(fill="both", expand=True)

    # === HEADER BANNER (pack top) ===
    header_frame = tk.Frame(main_frame, bg='#1A5276',
                            padx=pad_large, pady=max(8, int(12 * scale_factor)))
    header_frame.pack(fill='x', pady=(0, pad_medium))
    tk.Label(
        header_frame,
        text=f"📦  {slot_name} Slot — Pre-Assembly Scan",
        font=("Arial", font_size_header, "bold"),
        fg='white', bg='#1A5276'
    ).pack()

    # === INPUT GRID (pack top, below header) ===
    form_frame = tk.Frame(main_frame, bg='#34495E',
                          padx=pad_large, pady=max(8, int(12 * scale_factor)))
    form_frame.pack(fill='x', pady=(0, pad_medium))

    form_frame.columnconfigure(0, weight=1)
    form_frame.columnconfigure(1, weight=4)
    form_frame.columnconfigure(2, weight=0)
    form_frame.columnconfigure(3, weight=2)

    for col, text in enumerate(["Field", "Scan / Enter", "✓", "Hint"]):
        tk.Label(
            form_frame, text=text,
            font=("Arial", font_size_medium, "bold"),
            fg='#BDC3C7', bg='#34495E'
        ).grid(row=0, column=col, padx=pad_small, pady=pad_small, sticky='ew')

    field_defs = [
        ("HWDB QR Code",   'hwdb_qr'),
        ("CE Box SN",      'ce_box_sn'),
        ("Cover (last 4)", 'cover_last4'),
        ("FEMB ID ",  'femb_id_1'),
        ("FEMB ID [rescan]",  'femb_id_2'),
    ]

    for i, (label_text, key) in enumerate(field_defs, start=1):
        tk.Label(
            form_frame, text=label_text,
            font=("Arial", font_size_medium),
            fg='white', bg='#34495E',
            width=col_label_width, anchor='w'
        ).grid(row=i, column=0, padx=pad_small, pady=row_pady, sticky='w')

        entry = tk.Entry(
            form_frame,
            font=("Arial", font_size_medium),
            width=col_entry_width,
            relief='sunken'
        )
        entry.grid(row=i, column=1, padx=pad_small, pady=row_pady, sticky='ew')
        entries[key] = entry

        sl = tk.Label(
            form_frame, text="⏳",
            font=("Arial", font_size_medium),
            fg='white', bg='#34495E',
            width=col_status_width
        )
        sl.grid(row=i, column=2, padx=pad_small, pady=row_pady, sticky='ew')
        status_labels[key] = sl

        hl = tk.Label(
            form_frame, text="",
            font=("Arial", font_size_medium - 1),
            fg='#E74C3C', bg='#34495E', anchor='w'
        )
        hl.grid(row=i, column=3, padx=pad_small, pady=row_pady, sticky='ew')
        hint_labels[key] = hl

    # Bind validators
    validators = {
        'hwdb_qr':    validate_hwdb_qr,
        'ce_box_sn':  validate_ce_box,
        'cover_last4':validate_cover,
        'femb_id_1':  validate_femb1,
        'femb_id_2':  validate_femb2,
    }
    for key, fn in validators.items():
        entries[key].bind('<KeyRelease>', fn)
        entries[key].bind('<FocusOut>', fn)

    # Return key advances to next field; last field triggers submit
    key_order = ['hwdb_qr', 'ce_box_sn', 'cover_last4', 'femb_id_1', 'femb_id_2']
    for i, key in enumerate(key_order[:-1]):
        next_key = key_order[i + 1]
        entries[key].bind('<Return>', lambda _evt, nk=next_key: entries[nk].focus_set())
    entries['femb_id_2'].bind('<Return>', lambda _evt: on_submit())

    # === IMAGE CONTAINER — fills all remaining height ===
    img_container = tk.Frame(main_frame, bg='#2C3E50')
    img_container.pack(fill='both', expand=True)

    # Measure space already used by header + form so the image fills the rest
    root.update_idletasks()
    used_px = (header_frame.winfo_height() + form_frame.winfo_height()
               + pad_medium * 6 + pad_large * 2)
    remaining_px = max(150, screen_height - used_px)

    if image_path:
        try:
            img = Image.open(image_path)
            img_ratio = img.height / img.width
            target_height = remaining_px - pad_medium * 2
            target_width  = int(target_height / img_ratio)
            max_w = screen_width - pad_large * 4
            if target_width > max_w:
                target_width  = max_w
                target_height = int(target_width * img_ratio)
            # Apply optional caller-supplied scale (default 1.0 = unchanged)
            target_width  = max(1, int(target_width  * image_scale))
            target_height = max(1, int(target_height * image_scale))
            img   = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            img_lbl = tk.Label(img_container, image=photo, bg='#2C3E50')
            img_lbl.image = photo
            img_lbl.pack(expand=True)
        except Exception as img_err:
            print(f"Error loading image: {img_err}")

    # Error label and submit button float over the image container
    error_label = tk.Label(
        img_container, text="",
        font=("Arial", font_size_error, "bold"),
        fg='#E74C3C', bg='#2C3E50'
    )
    error_label.place(relx=0.02, rely=1.0, anchor='sw',
                      y=-max(8, int(14 * scale_factor)))

    submit_btn = tk.Button(
        img_container,
        text="Confirm & Continue",
        command=on_submit,
        font=("Arial", font_size_large, "bold"),
        bg='#FF9800', fg='white',
        padx=max(15, int(30 * scale_factor)),
        pady=max(5,  int(10 * scale_factor)),
        relief='raised', cursor='hand2',
        takefocus=False
    )
    submit_btn.place(relx=1.0, rely=1.0, anchor='se',
                     x=-max(10, int(20 * scale_factor)),
                     y=-max(8,  int(14 * scale_factor)))

    entries['hwdb_qr'].focus_set()
    root.mainloop()
    return result


def show_patch_panel_scan_popup(
    image_path=None,
    image_scale=1.0,
):
    """
    Pre-assembly popup for Patch Panel QC: collects the HWDB QR ID plus the
    Patch Panel board QR code / serial number (double-scan cross-check),
    using the same anti-typo pattern as the FEMB ID field in
    show_assembly_scan_popup.

    There is currently no fixed prefix/length rule for the Patch Panel SN
    (unlike FEMB's 'BNL...FEMB...' rule), so validation only requires a
    non-empty value that matches on both scans. Tighten `_is_valid_sn`
    below if/when a real Patch Panel SN format is defined. HWDB QR follows
    the same convention used for FEMB QC: must contain 'https://'.

    Returns dict: {'patch_panel_sn': <str>, 'hwdb_qr': <str>}
    """

    def _is_valid_sn(sn):
        return bool(sn)

    def _is_valid_hwdb(v):
        return bool(v) and 'https://' in v

    result = {'patch_panel_sn': None, 'hwdb_qr': None}
    field_valid = {'hwdb_qr': False, 'sn_1': False, 'sn_2': False}

    hints = {
        'hwdb_qr': "Must contain 'https://'",
        'sn_1': "Scan or type the Patch Panel QR / SN",
        'sn_2': "Must match scan 1",
    }

    entries = {}
    status_labels = {}
    hint_labels = {}

    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)

    def _set_status(key, state):
        e = entries[key]
        sl = status_labels[key]
        hl = hint_labels[key]
        if state == 'ok':
            e.config(bg='#90EE90')
            sl.config(text="✓", fg='#27AE60')
            hl.config(text="")
        elif state == 'mismatch':
            e.config(bg='#FFB6C1')
            sl.config(text="✗", fg='#E74C3C')
            hl.config(text="Does not match scan 1!")
        elif state == 'fail':
            e.config(bg='#FFB6C1')
            sl.config(text="✗", fg='#E74C3C')
            hl.config(text=hints[key])
        else:  # pending
            e.config(bg='white')
            sl.config(text="⏳", fg='white')
            hl.config(text="")

    def check_all_valid():
        if all(field_valid.values()):
            submit_btn.config(bg='#4CAF50', text="✓ Confirm & Continue")
            error_label.config(text="")
        else:
            submit_btn.config(bg='#FF9800', text="Confirm & Continue")

    def validate_hwdb(event=None):
        v = entries['hwdb_qr'].get().strip()
        ok = _is_valid_hwdb(v)
        field_valid['hwdb_qr'] = ok
        _set_status('hwdb_qr', 'ok' if ok else ('fail' if v else 'pending'))
        check_all_valid()

    def validate_sn1(event=None):
        v = entries['sn_1'].get().strip()
        ok = _is_valid_sn(v)
        field_valid['sn_1'] = ok
        _set_status('sn_1', 'ok' if ok else ('fail' if v else 'pending'))
        validate_sn2()

    def validate_sn2(event=None):
        v1 = entries['sn_1'].get().strip()
        v2 = entries['sn_2'].get().strip()
        if not v2:
            field_valid['sn_2'] = False
            _set_status('sn_2', 'pending')
        elif _is_valid_sn(v2) and v2 == v1:
            field_valid['sn_2'] = True
            _set_status('sn_2', 'ok')
        elif _is_valid_sn(v2):
            field_valid['sn_2'] = False
            _set_status('sn_2', 'mismatch')
        else:
            field_valid['sn_2'] = False
            _set_status('sn_2', 'fail')
        check_all_valid()

    def on_submit():
        if all(field_valid.values()):
            # '/' in a scanned QR (e.g. "BNL/CRU-PP/IO-1889-1B/00002") would
            # otherwise be read as path separators when this value is used
            # to build data/report folder names downstream -- replace with
            # '_' so the QR content survives intact without splitting into
            # nested directories.
            result['patch_panel_sn'] = entries['sn_2'].get().strip().replace('/', '_')
            result['hwdb_qr'] = entries['hwdb_qr'].get().strip()
            root.destroy()
        else:
            error_label.config(text="⚠ HWDB QR and both SN scans must be valid before continuing!", fg='#E74C3C')
            for key in ['hwdb_qr', 'sn_1', 'sn_2']:
                if not field_valid[key]:
                    entries[key].focus_set()
                    break

    # === Initialize window ===
    root = tk.Tk()
    root.title("Patch Panel - Visual Inspection / Scan QR Code")
    root.attributes('-fullscreen', True)
    root.bind("<Escape>", exit_fullscreen)
    root.configure(bg='#2C3E50')

    screen_width  = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    scale_factor  = min(screen_width / 1920, screen_height / 1080)

    font_size_medium = max(12, int(14 * scale_factor))
    font_size_large  = max(14, int(16 * scale_factor))
    font_size_header = max(16, int(20 * scale_factor))
    font_size_error  = max(11, int(14 * scale_factor))

    col_label_width  = max(16, int(20 * scale_factor))
    col_entry_width  = max(30, int(50 * scale_factor))
    col_status_width = max(4,  int(6  * scale_factor))

    pad_small  = max(3,  int(5  * scale_factor))
    pad_medium = max(5,  int(10 * scale_factor))
    pad_large  = max(10, int(20 * scale_factor))
    row_pady   = max(4,  int(8  * scale_factor))

    # === Main frame ===
    main_frame = tk.Frame(root, bg='#2C3E50', padx=pad_large, pady=pad_medium)
    main_frame.pack(fill="both", expand=True)

    # === HEADER BANNER (pack top) ===
    header_frame = tk.Frame(main_frame, bg='#1A5276',
                            padx=pad_large, pady=max(8, int(12 * scale_factor)))
    header_frame.pack(fill='x', pady=(0, pad_medium))
    tk.Label(
        header_frame,
        text="📦  Patch Panel — Visual Inspection / Scan QR Code",
        font=("Arial", font_size_header, "bold"),
        fg='white', bg='#1A5276'
    ).pack()

    # === INPUT GRID (pack top, below header) ===
    form_frame = tk.Frame(main_frame, bg='#34495E',
                          padx=pad_large, pady=max(8, int(12 * scale_factor)))
    form_frame.pack(fill='x', pady=(0, pad_medium))

    form_frame.columnconfigure(0, weight=1)
    form_frame.columnconfigure(1, weight=4)
    form_frame.columnconfigure(2, weight=0)
    form_frame.columnconfigure(3, weight=2)

    for col, text in enumerate(["Field", "Scan / Enter", "✓", "Hint"]):
        tk.Label(
            form_frame, text=text,
            font=("Arial", font_size_medium, "bold"),
            fg='#BDC3C7', bg='#34495E'
        ).grid(row=0, column=col, padx=pad_small, pady=pad_small, sticky='ew')

    field_defs = [
        ("HWDB QR ID",              'hwdb_qr'),
        ("Patch Panel SN",          'sn_1'),
        ("Patch Panel SN [rescan]", 'sn_2'),
    ]

    for i, (label_text, key) in enumerate(field_defs, start=1):
        tk.Label(
            form_frame, text=label_text,
            font=("Arial", font_size_medium),
            fg='white', bg='#34495E',
            width=col_label_width, anchor='w'
        ).grid(row=i, column=0, padx=pad_small, pady=row_pady, sticky='w')

        entry = tk.Entry(
            form_frame,
            font=("Arial", font_size_medium),
            width=col_entry_width,
            relief='sunken'
        )
        entry.grid(row=i, column=1, padx=pad_small, pady=row_pady, sticky='ew')
        entries[key] = entry

        sl = tk.Label(
            form_frame, text="⏳",
            font=("Arial", font_size_medium),
            fg='white', bg='#34495E',
            width=col_status_width
        )
        sl.grid(row=i, column=2, padx=pad_small, pady=row_pady, sticky='ew')
        status_labels[key] = sl

        hl = tk.Label(
            form_frame, text="",
            font=("Arial", font_size_medium - 1),
            fg='#E74C3C', bg='#34495E', anchor='w'
        )
        hl.grid(row=i, column=3, padx=pad_small, pady=row_pady, sticky='ew')
        hint_labels[key] = hl

    # Bind validators
    entries['hwdb_qr'].bind('<KeyRelease>', validate_hwdb)
    entries['hwdb_qr'].bind('<FocusOut>', validate_hwdb)
    entries['sn_1'].bind('<KeyRelease>', validate_sn1)
    entries['sn_1'].bind('<FocusOut>', validate_sn1)
    entries['sn_2'].bind('<KeyRelease>', validate_sn2)
    entries['sn_2'].bind('<FocusOut>', validate_sn2)

    # Return key advances to next field. The last field does NOT
    # auto-submit on Return -- barcode scanners send Enter right after a
    # scan, and auto-submitting there would skip straight to the next step
    # with no chance for the operator to visually double check the scan.
    # Require an explicit click on "Confirm & Continue" instead.
    entries['hwdb_qr'].bind('<Return>', lambda _evt: entries['sn_1'].focus_set())
    entries['sn_1'].bind('<Return>', lambda _evt: entries['sn_2'].focus_set())

    # === IMAGE CONTAINER — fills all remaining height ===
    img_container = tk.Frame(main_frame, bg='#2C3E50')
    img_container.pack(fill='both', expand=True)

    root.update_idletasks()
    used_px = (header_frame.winfo_height() + form_frame.winfo_height()
               + pad_medium * 6 + pad_large * 2)
    remaining_px = max(150, screen_height - used_px)

    if image_path:
        try:
            img = Image.open(image_path)
            img_ratio = img.height / img.width
            target_height = remaining_px - pad_medium * 2
            target_width  = int(target_height / img_ratio)
            max_w = screen_width - pad_large * 4
            if target_width > max_w:
                target_width  = max_w
                target_height = int(target_width * img_ratio)
            target_width  = max(1, int(target_width  * image_scale))
            target_height = max(1, int(target_height * image_scale))
            img   = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            img_lbl = tk.Label(img_container, image=photo, bg='#2C3E50')
            img_lbl.image = photo
            img_lbl.pack(expand=True)
        except Exception as img_err:
            print(f"Error loading image: {img_err}")

    error_label = tk.Label(
        img_container, text="",
        font=("Arial", font_size_error, "bold"),
        fg='#E74C3C', bg='#2C3E50'
    )
    error_label.place(relx=0.02, rely=1.0, anchor='sw',
                      y=-max(8, int(14 * scale_factor)))

    submit_btn = tk.Button(
        img_container,
        text="Confirm & Continue",
        command=on_submit,
        font=("Arial", font_size_large, "bold"),
        bg='#FF9800', fg='white',
        padx=max(15, int(30 * scale_factor)),
        pady=max(5,  int(10 * scale_factor)),
        relief='raised', cursor='hand2',
        takefocus=False
    )
    submit_btn.place(relx=1.0, rely=1.0, anchor='se',
                     x=-max(10, int(20 * scale_factor)),
                     y=-max(8,  int(14 * scale_factor)))

    entries['hwdb_qr'].focus_set()
    root.mainloop()
    return result


def show_patch_panel_disassembly_popup(
    title="Disassembly Validation",
    image_path=None,
    test_passed=True,
    original_sn="",
):
    """
    Disassembly-time re-scan/verify for Patch Panel QC. Single-field
    counterpart of show_disassembly_validation_popup (which carries the
    4-field FEMB CE box model) — Patch Panel only has one identifier to
    reconcile before packaging: its own SN/QR code.

    Returns dict: {'patch_panel_sn': {'scanned': str, 'match': bool}, 'all_valid': bool}
    """

    validation_results = {
        'patch_panel_sn': {'scanned': '', 'match': False},
        'all_valid': False
    }

    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)

    def check_all_valid():
        all_match = validation_results['patch_panel_sn']['match']
        validation_results['all_valid'] = all_match
        if all_match:
            submit_btn.config(state='normal', bg='#4CAF50', fg='white', text="✓ Confirm & Continue")
            error_label.config(text="")
        else:
            submit_btn.config(state='normal', bg='#FF9800', fg='white', text="Confirm & Continue")

    def on_submit():
        if validation_results['patch_panel_sn']['match']:
            root.destroy()
        else:
            error_label.config(text="⚠ Patch Panel SN must match before continuing! Please check and re-scan.", fg='#E74C3C')
            entry.focus_set()

    def on_change(event=None):
        # Same '/' -> '_' sanitization as the Phase 1 scan popup, so a
        # re-scan of the same physical QR still matches original_sn (which
        # was already sanitized when first recorded).
        scanned = entry.get().strip().replace('/', '_')
        validation_results['patch_panel_sn']['scanned'] = scanned
        if scanned == original_sn and scanned != '':
            validation_results['patch_panel_sn']['match'] = True
            entry.config(bg='#90EE90')
            orig_label.config(bg='#90EE90')
            status_label.config(text="✓", fg='#27AE60')
        elif scanned != '':
            validation_results['patch_panel_sn']['match'] = False
            entry.config(bg='#FFB6C1')
            orig_label.config(bg='#FFB6C1')
            status_label.config(text="✗", fg='#E74C3C')
        else:
            validation_results['patch_panel_sn']['match'] = False
            entry.config(bg='white')
            orig_label.config(bg='#f0f0f0')
            status_label.config(text="⏳", fg='white')
        check_all_valid()

    # === Initialize window ===
    root = tk.Tk()
    root.title(title)
    root.attributes('-fullscreen', True)
    root.bind("<Escape>", exit_fullscreen)
    root.configure(bg='#2C3E50')

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    scale_factor = min(screen_width / 1920, screen_height / 1080)

    font_size_medium = max(12, int(14 * scale_factor))
    font_size_large  = max(14, int(16 * scale_factor))
    font_size_header = max(16, int(20 * scale_factor))
    font_size_banner = max(20, int(28 * scale_factor))
    font_size_error  = max(11, int(14 * scale_factor))

    col_id_width = max(25, int(45 * scale_factor))

    pad_small  = max(3, int(5 * scale_factor))
    pad_medium = max(5, int(10 * scale_factor))
    pad_large  = max(10, int(20 * scale_factor))

    main_frame = tk.Frame(root, bg='#2C3E50', padx=pad_large, pady=pad_medium)
    main_frame.pack(fill="both", expand=True)

    # === SUBMIT BUTTON (pack FIRST to reserve space at bottom-right) ===
    button_frame = tk.Frame(main_frame, bg='#2C3E50')
    button_frame.pack(side='bottom', fill='x', pady=pad_medium)

    error_label = tk.Label(
        button_frame, text="",
        font=("Arial", font_size_error, "bold"),
        fg='#E74C3C', bg='#2C3E50'
    )
    error_label.pack(side='left', padx=(pad_large, 0))

    submit_btn = tk.Button(
        button_frame,
        text="Confirm & Continue",
        command=on_submit,
        font=("Arial", font_size_large, "bold"),
        bg='#FF9800', fg='white',
        padx=max(15, int(30 * scale_factor)),
        pady=max(5, int(10 * scale_factor)),
        relief='raised', cursor='hand2'
    )
    submit_btn.pack(side='right', padx=(0, pad_large * 2), pady=pad_medium)

    # === TEST RESULT BANNER ===
    result_frame = tk.Frame(main_frame, padx=pad_large, pady=max(8, int(15 * scale_factor)))
    if test_passed:
        result_frame.configure(bg='#27AE60')
        result_text = "✓ PATCH PANEL - TEST RESULT: PASS"
        result_color = '#27AE60'
    else:
        result_frame.configure(bg='#E74C3C')
        result_text = "✗ PATCH PANEL - TEST RESULT: FAIL"
        result_color = '#E74C3C'
    result_frame.pack(fill='x', pady=(0, pad_medium))

    tk.Label(
        result_frame, text=result_text,
        font=("Arial", font_size_banner, "bold"),
        fg='white', bg=result_color
    ).pack()

    # === ID VERIFICATION SECTION ===
    verify_frame = tk.Frame(main_frame, bg='#34495E', padx=pad_large, pady=max(8, int(15 * scale_factor)))
    verify_frame.pack(fill='both', expand=True, pady=(0, pad_medium))

    tk.Label(
        verify_frame, text="📋 Patch Panel SN Verification - Scan to Confirm",
        font=("Arial", font_size_header, "bold"),
        fg='white', bg='#34495E'
    ).pack(pady=(0, pad_medium))

    grid_frame = tk.Frame(verify_frame, bg='#34495E')
    grid_frame.pack(fill='x', expand=True)
    grid_frame.columnconfigure(0, weight=1)
    grid_frame.columnconfigure(1, weight=3)
    grid_frame.columnconfigure(2, weight=3)
    grid_frame.columnconfigure(3, weight=1)

    for col, text in enumerate(["Component", "Original SN", "Scan/Enter SN", "Status"]):
        tk.Label(
            grid_frame, text=text,
            font=("Arial", font_size_medium, "bold"),
            fg='#BDC3C7', bg='#34495E'
        ).grid(row=0, column=col, padx=pad_small, pady=pad_small, sticky='ew')

    tk.Label(
        grid_frame, text="Patch Panel",
        font=("Arial", font_size_medium),
        fg='white', bg='#34495E', anchor='w'
    ).grid(row=1, column=0, padx=pad_small, pady=max(4, int(8*scale_factor)), sticky='w')

    orig_label = tk.Label(
        grid_frame, text=original_sn,
        font=("Arial", font_size_medium, "bold"),
        fg='#2C3E50', bg='#f0f0f0', width=col_id_width,
        relief='sunken', padx=pad_medium
    )
    orig_label.grid(row=1, column=1, padx=pad_small, pady=max(4, int(8*scale_factor)), sticky='ew')

    entry = tk.Entry(grid_frame, font=("Arial", font_size_medium), width=col_id_width, relief='sunken')
    entry.grid(row=1, column=2, padx=pad_small, pady=max(4, int(8*scale_factor)), sticky='ew')
    entry.bind('<KeyRelease>', on_change)
    entry.bind('<FocusOut>', on_change)
    # No auto-submit on Return -- same reasoning as show_patch_panel_scan_popup:
    # a barcode scanner's trailing Enter shouldn't auto-close this popup.
    # Require an explicit click on "Confirm & Continue" instead.

    status_label = tk.Label(
        grid_frame, text="⏳",
        font=("Arial", font_size_medium),
        fg='white', bg='#34495E'
    )
    status_label.grid(row=1, column=3, padx=pad_small, pady=max(4, int(8*scale_factor)), sticky='ew')

    # === BOTTOM: Image display ===
    if image_path:
        try:
            img = Image.open(image_path)
            img_ratio = img.height / img.width
            img_height_ratio = 0.45 if screen_height < 900 else 0.55 if screen_height < 1200 else 0.65
            target_height = int(screen_height * img_height_ratio)
            target_width = int(target_height / img_ratio)
            max_img_width = screen_width - pad_large * 4
            if target_width > max_img_width:
                target_width = max_img_width
                target_height = int(target_width * img_ratio)
            img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            image_label = tk.Label(main_frame, image=photo, bg='#2C3E50')
            image_label.image = photo
            image_label.pack(pady=(0, pad_small))
        except Exception as img_err:
            print(f"Error loading image: {img_err}")

    entry.focus_set()
    root.mainloop()
    return validation_results
