import tkinter as tk
from tkinter.scrolledtext import ScrolledText
from tkinter import messagebox

def show_annotations(
    job_listing: str,
    requirements: list[str],
    spans: list[tuple[int, int]],
) -> tuple[str | None, list[str]]:
    """Display annotations and return the selected action and requirements."""

    window = tk.Tk()
    window.title("Requirement annotations")
    window.geometry("1100x650")
    window.columnconfigure((0, 1), weight=1, uniform="columns")
    window.rowconfigure(1, weight=1)

    action = None
    updated_requirements = requirements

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

    for i, req in enumerate(requirements, start=1):
        extracted.insert("end", f"{i}. {req}\n\n")

    listing.configure(state="disabled")
    extracted.configure(state="disabled")

    # Action callbacks.
    def select_action(selected_action: str) -> None:
        nonlocal action, updated_requirements

        if selected_action == "u":
            try:
                indices = {
                    int(i.strip()) - 1
                    for i in entry.get().split(",")
                }

                if any(i < 0 or i >= len(requirements) for i in indices):
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Invalid input",
                    f"Enter comma-separated numbers between 1 and {len(requirements)}."
                )
                return

            updated_requirements = [
                req for i, req in enumerate(requirements)
                if i not in indices
            ]

        action = selected_action
        window.destroy()

    # Action controls.
    controls = tk.Frame(window)
    controls.grid(row=2, column=0, columnspan=2, pady=10)

    tk.Button(
        controls,
        text="Validate",
        width=12,
        command=lambda: select_action("v")
    ).pack(side="left", padx=5)

    tk.Button(
        controls,
        text="Delete",
        width=12,
        command=lambda: select_action("d")
    ).pack(side="left", padx=5)

    tk.Label(
        controls,
        text="Requirements to remove (e.g. 1, 3, 5):"
    ).pack(side="left", padx=10)

    entry = tk.Entry(controls, width=25)
    entry.pack(side="left", padx=5)

    tk.Button(
        controls,
        text="Update",
        width=12,
        command=lambda: select_action("u")
    ).pack(side="left", padx=5)

    window.mainloop()

    return action, updated_requirements

if __name__ == "__main__":
    show_annotations(
        "What you bring\n- Python experience\n- Fluent English",
        ["Python experience", "Fluent English"],
        [(17, 34), (37, 51)],
    )