import os
import pandas as pd
import json
import tkinter as tk
import asyncio
import threading
from tkinter import filedialog, messagebox, ttk
from edge_tts import Communicate

# Hàm chọn file Excel
def select_file():
    file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls")])
    if file_path:
        entry_file.delete(0, tk.END)
        entry_file.insert(0, file_path)

# Hàm chọn thư mục lưu kết quả
def select_output_dir():
    folder_selected = filedialog.askdirectory()
    if folder_selected:
        entry_output.delete(0, tk.END)
        entry_output.insert(0, folder_selected)

# Hàm lấy tên bài học từ tên file
def get_lesson_name(file_path):
    return os.path.splitext(os.path.basename(file_path))[0]

# Hàm tạo âm thanh và file mapping JSON
async def create_audio_and_mapping(df, lesson_name, voice_code, suffix, base_output_dir, progress_bar):
    # Tên thư mục âm thanh (đường dẫn tương đối)
    audio_dir_name = f"audio_{lesson_name}_{suffix}"
    # Đường dẫn tuyệt đối để tạo thư mục trên máy tính
    full_output_dir = os.path.join(base_output_dir, audio_dir_name)
    os.makedirs(full_output_dir, exist_ok=True)

    words_col0 = df.iloc[:, 0].dropna().astype(str).tolist()
    words_col3 = df.iloc[:, 3].dropna().astype(str).tolist()
    
    total_items = len(words_col0)
    audio_mapping = []

    for idx, (word0, word3) in enumerate(zip(words_col0, words_col3)):
        word0 = word0.replace("’", "'").replace("“", '"').replace("”", '"')
        word3 = word3.replace("’", "'").replace("“", '"').replace("”", '"')

        # File name cơ bản
        fname0 = f"audio_{lesson_name}_{idx + 1}_col0.mp3"
        fname3 = f"audio_{lesson_name}_{idx + 1}_col3.mp3"

        # Đường dẫn tuyệt đối ĐỂ LƯU FILE
        abs_path0 = os.path.join(full_output_dir, fname0)
        abs_path3 = os.path.join(full_output_dir, fname3)

        # Lưu file âm thanh bằng đường dẫn tuyệt đối
        await Communicate(word0, voice_code).save(abs_path0)
        await Communicate(word3, voice_code).save(abs_path3)

        # Ghi vào JSON bằng ĐƯỜNG DẪN TƯƠNG ĐỐI (Dạng: audio_name/file.mp3)
        # Sử dụng dấu "/" để đồng nhất trên các nền tảng web/app
        audio_mapping.append({
            "text": word0, 
            "file": f"{audio_dir_name}/{fname0}"
        })
        audio_mapping.append({
            "text": word3, 
            "file": f"{audio_dir_name}/{fname3}"
        })
        
        # Cập nhật thanh tiến trình
        progress_val = ((idx + 1) / total_items) * 100
        progress_bar['value'] = progress_val
        root.update_idletasks()

    mapping_file_path = os.path.join(base_output_dir, f"mapping_{lesson_name}_{suffix}.json")
    with open(mapping_file_path, "w", encoding="utf-8") as f:
        json.dump(audio_mapping, f, ensure_ascii=False, indent=4)

    return full_output_dir, mapping_file_path

# Hàm tạo file JSON 6 cột
def create_lesson_json(df, lesson_name, suffix, base_output_dir):
    df = df.applymap(lambda x: str(x).replace("’", "'") if isinstance(x, str) else str(x))
    data = df.iloc[:, :6].fillna("").values.tolist()
    
    lesson_json_path = os.path.join(base_output_dir, f"{lesson_name}_{suffix}.json")
    with open(lesson_json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    return lesson_json_path

# Hàm xử lý chính
async def generate_all_async():
    file_path = entry_file.get()
    output_base_dir = entry_output.get()
    
    if not file_path or not output_base_dir:
        messagebox.showwarning("Cảnh báo", "Vui lòng chọn đầy đủ file Excel và thư mục lưu!")
        return
    
    voice_choice = voice_var.get()
    voice_mapping = {
        "Male": ("en-US-GuyNeural", "m"),
        "Female": ("en-US-JennyNeural", "f"),
        "Child": ("en-US-AriaNeural", "c")
    }

    voice_code, suffix = voice_mapping[voice_choice]
    btn_generate.config(state=tk.DISABLED)
    progress_bar['value'] = 0
    
    try:
        df = pd.read_excel(file_path)
        lesson_name = get_lesson_name(file_path)

        if df.shape[1] < 6:
            messagebox.showerror("Lỗi", "File Excel phải có ít nhất 6 cột!")
            return

        # 1. Tạo âm thanh và mapping
        await create_audio_and_mapping(df, lesson_name, voice_code, suffix, output_base_dir, progress_bar)
        
        # 2. Tạo file JSON 6 cột
        create_lesson_json(df, lesson_name, suffix, output_base_dir)

        messagebox.showinfo("Hoàn tất", f"Đã xuất dữ liệu thành công vào:\n{output_base_dir}")
        
        # Tự động mở thư mục sau khi xong
        os.startfile(output_base_dir)

    except Exception as e:
        messagebox.showerror("Lỗi", f"Lỗi khi thực hiện: {str(e)}")
    finally:
        btn_generate.config(state=tk.NORMAL)

# Chạy async trong luồng riêng
def start_process():
    threading.Thread(target=lambda: asyncio.run(generate_all_async()), daemon=True).start()

# Giao diện GUI
root = tk.Tk()
root.title("Công cụ Export Audio & JSON (Edge_TTS)")
root.geometry("650x450")

# --- Layout ---
tk.Label(root, text="1. Chọn file Excel nguồn:", font=('Segoe UI', 10, 'bold')).pack(pady=(15, 0), anchor="w", padx=25)
frame_file = tk.Frame(root)
frame_file.pack(fill="x", padx=25)
entry_file = tk.Entry(frame_file)
entry_file.pack(side=tk.LEFT, fill="x", expand=True, padx=(0, 5))
tk.Button(frame_file, text="Duyệt file", command=select_file, width=12).pack(side=tk.RIGHT)

tk.Label(root, text="2. Chọn thư mục xuất kết quả:", font=('Segoe UI', 10, 'bold')).pack(pady=(15, 0), anchor="w", padx=25)
frame_output = tk.Frame(root)
frame_output.pack(fill="x", padx=25)
entry_output = tk.Entry(frame_output)
entry_output.pack(side=tk.LEFT, fill="x", expand=True, padx=(0, 5))
tk.Button(frame_output, text="Chọn đích", command=select_output_dir, width=12).pack(side=tk.RIGHT)

tk.Label(root, text="3. Chọn giọng đọc:", font=('Segoe UI', 10, 'bold')).pack(pady=(15, 0), anchor="w", padx=25)
voice_var = tk.StringVar(value="Male")
voice_menu = ttk.Combobox(root, textvariable=voice_var, values=["Male", "Female", "Child"], state="readonly")
voice_menu.pack(fill="x", padx=25, pady=5)

tk.Label(root, text="Tiến độ thực hiện:", font=('Segoe UI', 9)).pack(pady=(20, 0), anchor="w", padx=25)
progress_bar = ttk.Progressbar(root, orient="horizontal", mode="determinate")
progress_bar.pack(fill="x", padx=25, pady=5)

btn_generate = tk.Button(root, text="BẮT ĐẦU TẠO TẤT CẢ", command=start_process, bg="#28a745", fg="white", font=('Segoe UI', 11, 'bold'), height=2)
btn_generate.pack(pady=30, padx=25, fill="x")

root.mainloop()