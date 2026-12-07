
from __future__ import annotations

import queue
import hashlib
import threading
import traceback
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from tkinterdnd2 import DND_FILES, TkinterDnD

from converter import (
    convert_one,
    collect_images,
    RAW_EXTENSIONS,
    SUPPORTED_PIL_EXTENSIONS,
    ALL_SUPPORTED_EXTENSIONS,
)

APP_TITLE = "Universal Image to JPG Converter"

# Fixed conversion settings
JPG_QUALITY = 100
JPG_BACKGROUND = "white"


def _safe_extract_zip(archive_path: Path, destination: Path):
    """Extract regular ZIP files safely, rejecting traversal and symlinks."""

    archive_path = Path(archive_path)
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(archive_path, "r") as archive:
        entries = archive.infolist()

        if len(entries) > 100000:
            raise ValueError(
                "ZIP contains too many entries (maximum 100,000)."
            )

        total_size = sum(entry.file_size for entry in entries)

        if total_size > 20 * 1024 * 1024 * 1024:
            raise ValueError(
                "ZIP expands to more than the 20 GB safety limit."
            )

        for entry in entries:

            normalized = entry.filename.replace("\\", "/")
            parts = [
                part for part in normalized.split("/")
                if part not in ("", ".")
            ]

            if not normalized or normalized.startswith("/") or not parts:
                raise ValueError(
                    f"Unsafe path in ZIP: {entry.filename}"
                )

            if any(part == ".." for part in parts) or ":" in parts[0]:
                raise ValueError(
                    f"Unsafe path in ZIP: {entry.filename}"
                )

            unix_mode = (entry.external_attr >> 16) & 0o170000

            if unix_mode == stat.S_IFLNK:
                raise ValueError(
                    f"Symbolic links are not allowed: {entry.filename}"
                )

            # Shorten long filenames to avoid Windows path-length issues.
            shortened_parts = []

            for index, part in enumerate(parts):

                is_filename = (
                    index == len(parts) - 1 and not entry.is_dir()
                )

                suffix = Path(part).suffix if is_filename else ""
                stem = part[:-len(suffix)] if suffix else part
                limit = 60

                if len(part) > limit:
                    digest = hashlib.sha1(
                        part.encode("utf-8")
                    ).hexdigest()[:8]

                    keep = max(
                        1,
                        limit - len(suffix) - len(digest) - 1
                    )

                    part = f"{stem[:keep]}_{digest}{suffix}"

                shortened_parts.append(part)

            # Also limit the complete relative path.
            relative_length = (
                sum(len(part) for part in shortened_parts)
                + len(shortened_parts) - 1
            )

            if relative_length > 160:

                excess = relative_length - 160

                for index in range(
                    len(shortened_parts) - 1, -1, -1
                ):

                    part = shortened_parts[index]

                    is_filename = (
                        index == len(shortened_parts) - 1
                        and not entry.is_dir()
                    )

                    suffix = Path(part).suffix if is_filename else ""
                    stem = part[:-len(suffix)] if suffix else part

                    minimum = 12
                    reduction = min(
                        excess,
                        max(0, len(stem) - minimum)
                    )

                    if reduction:

                        digest = hashlib.sha1(
                            part.encode("utf-8")
                        ).hexdigest()[:8]

                        keep = max(
                            1,
                            len(stem) - reduction - len(digest) - 1
                        )

                        shortened_parts[index] = (
                            f"{stem[:keep]}_{digest}{suffix}"
                        )

                        excess -= reduction

                    if excess <= 0:
                        break

            target = (
                destination / Path(*shortened_parts)
            ).resolve()

            try:
                target.relative_to(destination)
            except ValueError:
                raise ValueError(
                    f"Unsafe path in ZIP: {entry.filename}"
                )

            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue

            # Extract only supported image files.
            if (
                Path(entry.filename).suffix.lower()
                not in ALL_SUPPORTED_EXTENSIONS
            ):
                continue

            target.parent.mkdir(parents=True, exist_ok=True)

            with archive.open(entry, "r") as source:
                with open(target, "wb") as output:
                    shutil.copyfileobj(source, output)


class ImageConverterApp:

    def __init__(self, root):

        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("850x680")
        self.root.minsize(500, 400)
        self.root.resizable(True, True)

        self.selected_files = []
        self.selected_folders = []
        self.selected_zips = []

        self.messages = queue.Queue()
        self.worker = None
        self.running = False

        self.output_var = tk.StringVar(
            value=str(
                Path.home() / "Pictures" / "JPG_Converted"
            )
        )

        self.recursive_var = tk.BooleanVar(value=True)
        self.keep_structure_var = tk.BooleanVar(value=True)

        self.status_var = tk.StringVar(
            value="Add images or folders to begin."
        )

        self._build_ui()
        self._poll_queue()

    # ---------------- SCROLLABLE UI ----------------

    def _build_ui(self):

        container = ttk.Frame(self.root)
        container.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            container,
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=self.canvas.yview
        )

        self.canvas.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(side="right", fill="y")

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        outer = ttk.Frame(
            self.canvas,
            padding=16
        )

        self.window_id = self.canvas.create_window(
            (0, 0),
            window=outer,
            anchor="nw"
        )

        outer.bind(
            "<Configure>",
            self._update_scroll_region
        )

        self.canvas.bind(
            "<Configure>",
            self._resize_content
        )

        # Mouse-wheel scrolling on Windows.
        self.canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel
        )

        # ---------------- HEADER ----------------

        ttk.Label(
            outer,
            text="Universal Image Converter",
            font=("Segoe UI", 20, "bold")
        ).pack(anchor="w")

        ttk.Label(
            outer,
            text="Convert images, folders and ZIP archives to JPG.",
            foreground="#555"
        ).pack(
            anchor="w",
            pady=(3, 15)
        )

        # ---------------- ACTION BUTTONS ----------------

        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=(0, 10))

        button_definitions = [
            ("Add Images", self.add_files),
            ("Add Folder", self.add_folder),
            ("Add ZIP", self.add_zip),
            ("Remove Selected", self.remove_selected),
            ("Clear List", self.clear_list),
        ]

        for index, (label, command) in enumerate(
            button_definitions
        ):

            row = index // 3
            column = index % 3

            actions.columnconfigure(
                column,
                weight=1
            )

            ttk.Button(
                actions,
                text=label,
                command=command
            ).grid(
                row=row,
                column=column,
                sticky="ew",
                padx=3,
                pady=3
            )

        # ---------------- INPUT LIST ----------------

        list_frame = ttk.LabelFrame(
            outer,
            text="Input Queue",
            padding=8
        )

        list_frame.pack(
            fill="both",
            expand=True
        )

        self.listbox = tk.Listbox(
            list_frame,
            selectmode=tk.EXTENDED,
            height=10
        )

        list_scrollbar = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=self.listbox.yview
        )

        self.listbox.configure(
            yscrollcommand=list_scrollbar.set
        )

        self.listbox.pack(
            side="left",
            fill="both",
            expand=True
        )

        list_scrollbar.pack(
            side="right",
            fill="y"
        )

        # ---------------- DRAG AND DROP ----------------

        self.drop_label = ttk.Label(
            outer,
            text=(
                "DRAG & DROP IMAGES, FOLDERS OR ZIP FILES HERE\n"
                "PNG | JPG | WEBP | TIFF | HEIC | AVIF | RAW"
            ),
            anchor="center",
            justify="center",
            relief="groove",
            padding=20,
            font=("Segoe UI", 11, "bold")
        )

        self.drop_label.pack(
            fill="x",
            pady=12
        )

        self._enable_drag_drop()

        # ---------------- SETTINGS ----------------

        settings = ttk.LabelFrame(
            outer,
            text="Conversion Settings",
            padding=10
        )

        settings.pack(
            fill="x",
            pady=5
        )

        # Output folder

        output_row = ttk.Frame(settings)
        output_row.pack(fill="x")

        ttk.Label(
            output_row,
            text="Output Folder:"
        ).pack(
            side="left",
            padx=(0, 8)
        )

        ttk.Entry(
            output_row,
            textvariable=self.output_var
        ).pack(
            side="left",
            fill="x",
            expand=True
        )

        ttk.Button(
            output_row,
            text="Browse",
            command=self.choose_output
        ).pack(
            side="left",
            padx=(8, 0)
        )

        # Folder options

        ttk.Checkbutton(
            settings,
            text="Include subfolders when scanning folders",
            variable=self.recursive_var
        ).pack(
            anchor="w",
            pady=(10, 2)
        )

        ttk.Checkbutton(
            settings,
            text="Preserve folder structure in output",
            variable=self.keep_structure_var
        ).pack(
            anchor="w",
            pady=2
        )

        # Fixed conversion settings information

        ttk.Label(
            settings,
            text="JPG Quality: 100%  |  Background: White",
            foreground="#555"
        ).pack(
            anchor="w",
            pady=(8, 0)
        )

        # ---------------- CONVERSION BUTTON AND PROGRESS ----------------

        bottom = ttk.Frame(outer)
        bottom.pack(
            fill="x",
            pady=10
        )

        self.convert_button = ttk.Button(
            bottom,
            text="CONVERT TO JPG",
            command=self.start_conversion
        )

        self.convert_button.pack(
            side="left"
        )

        self.progress = ttk.Progressbar(
            bottom,
            mode="determinate"
        )

        self.progress.pack(
            side="left",
            fill="x",
            expand=True,
            padx=12
        )

        # ---------------- STATUS ----------------

        ttk.Label(
            outer,
            textvariable=self.status_var,
            anchor="w",
            wraplength=750
        ).pack(
            fill="x"
        )

        ttk.Label(
            outer,
            text=(
                "ZIP archives are scanned recursively; only JPG files "
                "are written to output. Original files are never modified. "
                "Animated images and multi-page files use their first "
                "frame/page."
            ),
            foreground="#666",
            wraplength=750,
            justify="left"
        ).pack(
            anchor="w",
            pady=8
        )

    # ---------------- SCROLLING FUNCTIONS ----------------

    def _update_scroll_region(self, event=None):

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def _resize_content(self, event):

        self.canvas.itemconfigure(
            self.window_id,
            width=event.width
        )

    def _on_mousewheel(self, event):

        self.canvas.yview_scroll(
            int(-1 * (event.delta / 120)),
            "units"
        )

    # ---------------- DRAG AND DROP ----------------

    def _enable_drag_drop(self):

        self.drop_label.drop_target_register(DND_FILES)

        self.drop_label.dnd_bind(
            "<<Drop>>",
            self._on_drop
        )

        self.listbox.drop_target_register(DND_FILES)

        self.listbox.dnd_bind(
            "<<Drop>>",
            self._on_drop
        )

    def _on_drop(self, event):

        if self.running:
            return

        try:

            paths = self.root.tk.splitlist(event.data)

            for raw_path in paths:

                path = Path(raw_path)

                if path.is_dir():

                    self._add_folder_path(path)

                elif (
                    path.is_file()
                    and path.suffix.lower() == ".zip"
                ):

                    self._add_zip_path(path)

                elif path.is_file():

                    self._add_file_path(path)

            self._refresh_list()

        except Exception as exc:

            messagebox.showerror(
                "Drag and Drop Error",
                str(exc)
            )

    # ---------------- INPUT FILES ----------------

    def _add_file_path(self, path):

        if path.suffix.lower() in (
            SUPPORTED_PIL_EXTENSIONS | RAW_EXTENSIONS
        ):

            if path not in self.selected_files:
                self.selected_files.append(path)

    def _add_folder_path(self, path):

        if path not in self.selected_folders:
            self.selected_folders.append(path)

    def add_files(self):

        paths = filedialog.askopenfilenames(
            title="Select Images",
            filetypes=[
                (
                    "Supported Images",
                    "*.jpg *.jpeg *.png *.webp *.bmp *.gif "
                    "*.tif *.tiff *.ico *.heic *.heif *.avif "
                    "*.cr2 *.cr3 *.nef *.arw *.dng *.raf "
                    "*.orf *.rw2 *.pef *.sr2 *.srf *.srw"
                ),
                ("All Files", "*.*")
            ]
        )

        for item in paths:
            self._add_file_path(Path(item))

        self._refresh_list()

    def add_folder(self):

        path = filedialog.askdirectory(
            title="Select Image Folder"
        )

        if path:
            self._add_folder_path(Path(path))
            self._refresh_list()

    def _add_zip_path(self, path):

        path = Path(path)

        if path.is_file() and path.suffix.lower() == ".zip":

            if path not in self.selected_zips:
                self.selected_zips.append(path)

    def add_zip(self):

        paths = filedialog.askopenfilenames(
            title="Select ZIP Archives",
            filetypes=[
                ("ZIP Archives", "*.zip"),
                ("All Files", "*.*")
            ]
        )

        for item in paths:
            self._add_zip_path(Path(item))

        self._refresh_list()

    def choose_output(self):

        path = filedialog.askdirectory(
            title="Choose Output Folder"
        )

        if path:
            self.output_var.set(path)

    # ---------------- LIST MANAGEMENT ----------------

    def _display_entries(self):

        return (
            [("file", p) for p in self.selected_files]
            +
            [("folder", p) for p in self.selected_folders]
            +
            [("zip", p) for p in self.selected_zips]
        )

    def _refresh_list(self):

        self.listbox.delete(0, tk.END)

        for kind, path in self._display_entries():

            prefix = {
                "file": "[FILE] ",
                "folder": "[FOLDER] ",
                "zip": "[ZIP] "
            }[kind]

            self.listbox.insert(
                tk.END,
                prefix + str(path)
            )

        self.status_var.set(
            f"{len(self.selected_files)} files | "
            f"{len(self.selected_folders)} folders | "
            f"{len(self.selected_zips)} ZIP files selected"
        )

    def remove_selected(self):

        indices = list(self.listbox.curselection())
        entries = self._display_entries()

        for index in reversed(indices):

            kind, path = entries[index]

            if kind == "file":

                self.selected_files.remove(path)

            elif kind == "folder":

                self.selected_folders.remove(path)

            elif kind == "zip":

                self.selected_zips.remove(path)

        self._refresh_list()

    def clear_list(self):

        if self.running:
            return

        self.selected_files.clear()
        self.selected_folders.clear()
        self.selected_zips.clear()

        self._refresh_list()

    # ---------------- CONVERSION ----------------

    def start_conversion(self):

        if self.running:
            return

        if (
            not self.selected_files
            and not self.selected_folders
            and not self.selected_zips
        ):

            messagebox.showwarning(
                "No Input",
                "Please add images, folders or ZIP files first."
            )

            return

        if not self.output_var.get().strip():

            messagebox.showwarning(
                "Output Folder",
                "Please select an output folder."
            )

            return

        output = Path(
            self.output_var.get()
        ).expanduser()

        tasks = []

        for file_path in self.selected_files:

            tasks.append(
                (file_path, file_path.parent)
            )

        for folder in self.selected_folders:

            tasks.extend(
                collect_images(
                    folder,
                    recursive=self.recursive_var.get(),
                    base_dir=folder
                )
            )

        # Remove duplicate input files.

        unique = {}

        for path, base in tasks:

            unique[str(path.resolve()).lower()] = (
                path,
                base
            )

        tasks = list(unique.values())

        # Avoid converting images already inside output folder.

        output_resolved = output.resolve()

        filtered_tasks = []

        for path, base in tasks:

            try:
                path.resolve().relative_to(output_resolved)

            except ValueError:
                filtered_tasks.append((path, base))

        tasks = filtered_tasks

        if not tasks and not self.selected_zips:

            messagebox.showinfo(
                "No Images",
                "No supported images were found."
            )

            return

        self.running = True

        self.convert_button.configure(
            state="disabled"
        )

        self.progress.configure(
            maximum=max(1, len(tasks)),
            value=0
        )

        self.status_var.set(
            f"Preparing {len(tasks)} images..."
        )

        # Quality and background are fixed.

        options = {
            "quality": JPG_QUALITY,
            "background": JPG_BACKGROUND,
            "preserve_structure": self.keep_structure_var.get(),
            "output": output
        }

        self.worker = threading.Thread(
            target=self._convert_worker,
            args=(
                tasks,
                list(self.selected_zips),
                options
            ),
            daemon=True
        )

        self.worker.start()

    def _convert_worker(self, tasks, zip_files, options):

        success = 0
        failed = 0
        output_root = options["output"]

        try:

            output_root.mkdir(
                parents=True,
                exist_ok=True
            )

            jobs = [
                (
                    source,
                    base_dir,
                    output_root,
                    options["preserve_structure"]
                )
                for source, base_dir in tasks
            ]

            # Extract ZIP files into a temporary workspace.

            with tempfile.TemporaryDirectory(
                prefix="image_to_jpg_"
            ) as temp_name:

                temp_root = Path(temp_name)

                for zip_index, archive_path in enumerate(
                    zip_files,
                    start=1
                ):

                    extract_root = (
                        temp_root / f"archive_{zip_index}"
                    )

                    extract_root.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                    self.messages.put(
                        (
                            "status",
                            f"Reading ZIP: {archive_path.name}"
                        )
                    )

                    _safe_extract_zip(
                        archive_path,
                        extract_root
                    )

                    archive_images = collect_images(
                        extract_root,
                        recursive=True,
                        base_dir=extract_root
                    )

                    # Prevent collisions between ZIP archives.

                    if len(zip_files) == 1 and not tasks:

                        archive_output = output_root

                    else:

                        archive_output = (
                            output_root / archive_path.stem
                        )

                    jobs.extend(
                        (
                            source,
                            base_dir,
                            archive_output,
                            True
                        )
                        for source, base_dir in archive_images
                    )

                total = len(jobs)

                self.messages.put(
                    ("total", total)
                )

                for index, (
                    source,
                    base_dir,
                    destination_root,
                    preserve_structure
                ) in enumerate(jobs, start=1):

                    try:

                        if preserve_structure:

                            try:

                                relative_parent = (
                                    source.parent.relative_to(base_dir)
                                )

                            except ValueError:

                                relative_parent = Path()

                            destination_dir = (
                                destination_root / relative_parent
                            )

                        else:

                            destination_dir = destination_root

                        destination_dir.mkdir(
                            parents=True,
                            exist_ok=True
                        )

                        target = (
                            destination_dir / (source.stem + ".jpg")
                        )

                        result = convert_one(
                            source,
                            target,
                            quality=JPG_QUALITY,
                            background=JPG_BACKGROUND
                        )

                        success += 1

                        self.messages.put(
                            (
                                "item",
                                index,
                                total,
                                f"Converted: {source.name} -> {result.name}"
                            )
                        )

                    except Exception as exc:

                        failed += 1

                        self.messages.put(
                            (
                                "item",
                                index,
                                total,
                                f"Failed: {source.name} - {exc}"
                            )
                        )

            self.messages.put(
                (
                    "done",
                    success,
                    failed,
                    str(output_root)
                )
            )

        except Exception as exc:

            self.messages.put(
                (
                    "fatal",
                    str(exc),
                    traceback.format_exc()
                )
            )

    # ---------------- PROGRESS ----------------

    def _poll_queue(self):

        try:

            while True:

                item = self.messages.get_nowait()

                if item[0] == "total":

                    self.progress.configure(
                        maximum=max(1, item[1]),
                        value=0
                    )

                    self.status_var.set(
                        f"Found {item[1]} images to convert."
                    )

                elif item[0] == "status":

                    self.status_var.set(item[1])

                elif item[0] == "item":

                    _, index, total, message = item

                    self.progress.configure(
                        value=index,
                        maximum=max(1, total)
                    )

                    self.status_var.set(
                        f"{index}/{total}: {message}"
                    )

                elif item[0] == "done":

                    _, success, failed, output = item

                    self.running = False

                    self.convert_button.configure(
                        state="normal"
                    )

                    self.status_var.set(
                        f"Finished: {success} converted, {failed} failed."
                    )

                    messagebox.showinfo(
                        "Conversion Complete",
                        f"Converted: {success}\n"
                        f"Failed: {failed}\n\n"
                        f"Output Folder:\n{output}"
                    )

                elif item[0] == "fatal":

                    _, error, details = item

                    self.running = False

                    self.convert_button.configure(
                        state="normal"
                    )

                    messagebox.showerror(
                        "Conversion Error",
                        error + "\n\n" + details
                    )

        except queue.Empty:
            pass

        self.root.after(
            100,
            self._poll_queue
        )


# ---------------- APPLICATION START ----------------

def main():

    root = TkinterDnD.Tk()

    try:

        style = ttk.Style()

        if "vista" in style.theme_names():
            style.theme_use("vista")

    except Exception:
        pass

    ImageConverterApp(root)

    root.mainloop()


if __name__ == "__main__":
    main()
