import requests
import json
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

OLLAMA_URL = "http://localhost:11434"


def list_models():
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags")
        return [m["name"] for m in resp.json().get("models", [])]
    except Exception:
        return []


def pull_model(model_name, model_var, model_menu):
    def do_pull():
        try:
            with requests.post(
                f"{OLLAMA_URL}/api/pull", json={"name": model_name}, stream=True
            ) as resp:
                for line in resp.iter_lines():
                    pass
            models = list_models()
            model_menu["values"] = models
            if model_name in models:
                model_var.set(model_name)
            messagebox.showinfo("Erfolg", f"Modell '{model_name}' wurde gepullt.")
        except Exception as e:
            messagebox.showerror("Fehler", f"Modell konnte nicht geladen werden: {e}")

    threading.Thread(target=do_pull, daemon=True).start()


def chat(model_name, prompt, output_widget, stop_event):
    try:
        with requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": model_name, "prompt": prompt},
            stream=True,
        ) as resp:
            output_widget.config(state="normal")
            output_widget.delete("1.0", tk.END)
            for line in resp.iter_lines():
                if stop_event.is_set():
                    break
                if line:
                    data = line.decode()
                    try:
                        obj = json.loads(data)
                        if "response" in obj:
                            output_widget.insert(tk.END, obj["response"])
                            output_widget.see(tk.END)
                            output_widget.update()
                    except Exception as e:
                        output_widget.insert(tk.END, f"\n[Fehler: {e}]")
            output_widget.config(state="disabled")
    except Exception as e:
        output_widget.config(state="normal")
        output_widget.insert(tk.END, f"\n[Fehler: {e}]")
        output_widget.config(state="disabled")


def start_chat(model_var, prompt_entry, output_widget, stop_event, btn_send, btn_stop):
    btn_send.config(state="disabled")
    btn_stop.config(state="normal")
    stop_event.clear()
    model = model_var.get()
    prompt = prompt_entry.get("1.0", tk.END).strip()
    threading.Thread(
        target=chat, args=(model, prompt, output_widget, stop_event), daemon=True
    ).start()


def stop_chat(stop_event, btn_send, btn_stop):
    stop_event.set()
    btn_send.config(state="normal")
    btn_stop.config(state="disabled")


def main():
    root = tk.Tk()
    root.title("Ollama Chat UI")
    root.geometry("700x600")
    root.resizable(False, False)

    frm_top = ttk.Frame(root, padding=10)
    frm_top.pack(fill="x")

    frm_pull = ttk.Frame(root, padding=(10, 0, 10, 10))
    frm_pull.pack(fill="x")

    frm_prompt = ttk.Frame(root, padding=(10, 0, 10, 10))
    frm_prompt.pack(fill="x")

    frm_output = ttk.Frame(root, padding=(10, 0, 10, 10))
    frm_output.pack(fill="both", expand=True)

    frm_buttons = ttk.Frame(root, padding=(10, 0, 10, 10))
    frm_buttons.pack(fill="x")

    ttk.Label(frm_top, text="Modell:").pack(side="left")
    models = list_models()
    if not models:
        models = ["llama3", "gemma3:27b"]
    model_var = tk.StringVar(value=models[0])
    model_menu = ttk.Combobox(
        frm_top, textvariable=model_var, values=models, state="readonly", width=30
    )
    model_menu.pack(side="left", padx=(5, 0))

    ttk.Label(frm_pull, text="Neues Modell pullen:").pack(side="left")
    pull_entry = ttk.Entry(frm_pull, width=30)
    pull_entry.pack(side="left", padx=(5, 0))

    def on_pull():
        name = pull_entry.get().strip()
        if name:
            pull_model(name, model_var, model_menu)
        else:
            messagebox.showwarning("Hinweis", "Bitte Modellnamen eingeben.")

    pull_btn = ttk.Button(frm_pull, text="Pull", command=on_pull)
    pull_btn.pack(side="left", padx=(5, 0))

    ttk.Label(frm_prompt, text="Prompt:").pack(anchor="w")
    prompt_entry = scrolledtext.ScrolledText(
        frm_prompt, width=80, height=5, font=("Consolas", 11)
    )
    prompt_entry.pack(fill="x")

    ttk.Label(frm_output, text="Antwort:").pack(anchor="w")
    output_widget = scrolledtext.ScrolledText(
        frm_output, width=80, height=18, font=("Consolas", 11), state="disabled"
    )
    output_widget.pack(fill="both", expand=True)

    stop_event = threading.Event()

    btn_send = ttk.Button(
        frm_buttons,
        text="Senden",
        command=lambda: start_chat(
            model_var, prompt_entry, output_widget, stop_event, btn_send, btn_stop
        ),
    )
    btn_send.pack(side="left", fill="x", expand=True, padx=(0, 5))

    btn_stop = ttk.Button(
        frm_buttons,
        text="Stoppen",
        command=lambda: stop_chat(stop_event, btn_send, btn_stop),
        state="disabled",
    )
    btn_stop.pack(side="left", fill="x", expand=True, padx=(5, 0))

    root.mainloop()


if __name__ == "__main__":
    main()
