import tkinter as tk
from tkinter.scrolledtext import ScrolledText

def show_annotations(
    job_listing: str,
    requirements: list[str],
    spans: list[tuple[int, int]],
) -> None:
    """Highlight job_listing[start:end] and show the extracted requirements."""
    window = tk.Tk()
    window.title("Requirement annotations")
    window.geometry("1100x650")
    window.columnconfigure((0, 1), weight=1, uniform="columns")
    window.rowconfigure(1, weight=1)

    def make_column(title, column):
        tk.Label(window, text=title, font="TkHeadingFont").grid(
            row=0, column=column, pady=8
        )
        box = ScrolledText(window, wrap="word", padx=10, pady=10, spacing3=5)
        box.grid(row=1, column=column, sticky="nsew", padx=5, pady=5)
        return box

    listing = make_column("Job listing", 0)
    extracted = make_column("Requirements", 1)

    listing.insert("1.0", job_listing)
    listing.tag_configure("requirement", background="yellow", foreground="black")
    for start, end in spans:
        listing.tag_add("requirement", f"1.0+{start}c", f"1.0+{end}c")

    extracted.insert("1.0", "\n\n".join(requirements))
    listing.configure(state="disabled")
    extracted.configure(state="disabled")
    window.mainloop()

if __name__ == "__main__":
    show_annotations(
        "What you bring\n- Python experience\n- Fluent English",
        ["Python experience", "Fluent English"],
        [(17, 34), (37, 51)],
    )