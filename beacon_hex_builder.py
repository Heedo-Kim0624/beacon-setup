"""
nRF52840 Dongle Beacon HEX Builder GUI
DEVICE_NAME을 입력받아 main.c를 수정하고 빌드하여 HEX 파일을 생성합니다.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import subprocess
import os
import re
import threading
import shutil

# ============================================================
# 경로 설정
# ============================================================

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SDK_BASE = os.path.join(
    SCRIPT_DIR, "Device", "nRF5_SDK_17.1.0_ddde560",
    "nRF5_SDK_17.1.0_ddde560"
)
PROJECT_DIR = os.path.join(SDK_BASE, "projects", "beacon_attendance")
BUILD_DIR = os.path.join(
    PROJECT_DIR, "pca10056", "s140", "armgcc"
)
MAIN_C_PATH = os.path.join(PROJECT_DIR, "main.c")
MAKE_EXE = r"C:\Program Files (x86)\GnuWin32\bin\make.exe"
HEX_OUTPUT = os.path.join(BUILD_DIR, "_build", "nrf52840_xxaa.hex")


def update_device_name(name: str) -> bool:
    """main.c의 DEVICE_NAME 매크로를 변경한다."""
    with open(MAIN_C_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    new_content = re.sub(
        r'#define\s+DEVICE_NAME\s+"[^"]*"',
        f'#define DEVICE_NAME             "{name}"',
        content
    )

    if new_content == content:
        return False

    with open(MAIN_C_PATH, "w", encoding="utf-8") as f:
        f.write(new_content)
    return True


def build_hex() -> tuple[bool, str]:
    """make를 실행하여 HEX 파일을 빌드한다."""
    # clean
    build_output_dir = os.path.join(BUILD_DIR, "_build")
    if os.path.exists(build_output_dir):
        shutil.rmtree(build_output_dir)

    result = subprocess.run(
        [MAKE_EXE],
        cwd=BUILD_DIR,
        capture_output=True,
        text=True,
        timeout=120,
    )

    output = result.stdout + result.stderr

    if result.returncode != 0:
        return False, output

    if not os.path.exists(HEX_OUTPUT):
        return False, output + "\nHEX file not found after build."

    return True, output


class BeaconHexBuilderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("nRF52840 Beacon HEX Builder")
        self.root.resizable(False, False)

        self._build_ui()
        self._load_current_name()

    # --------------------------------------------------------
    # UI
    # --------------------------------------------------------

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 제목
        title = ttk.Label(
            main_frame,
            text="nRF52840 Beacon HEX Builder",
            font=("Segoe UI", 14, "bold"),
        )
        title.pack(pady=(0, 15))

        # 디바이스 이름 입력
        name_frame = ttk.LabelFrame(main_frame, text="Device Name 설정", padding=10)
        name_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(name_frame, text="BLE 광고 이름:").pack(anchor=tk.W)

        input_row = ttk.Frame(name_frame)
        input_row.pack(fill=tk.X, pady=(5, 0))

        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(
            input_row, textvariable=self.name_var, font=("Consolas", 12)
        )
        self.name_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.char_label = ttk.Label(input_row, text="0/20", width=6)
        self.char_label.pack(side=tk.RIGHT, padx=(8, 0))

        self.name_var.trace_add("write", self._on_name_changed)

        hint = ttk.Label(
            name_frame,
            text="nRF Connect 앱에서 이 이름으로 표시됩니다 (최대 20자)",
            foreground="gray",
        )
        hint.pack(anchor=tk.W, pady=(4, 0))

        # 빌드 버튼
        self.build_btn = ttk.Button(
            main_frame,
            text="HEX 파일 생성",
            command=self._on_build_click,
        )
        self.build_btn.pack(fill=tk.X, ipady=8, pady=(5, 10))

        # 상태 표시
        status_frame = ttk.LabelFrame(main_frame, text="상태", padding=10)
        status_frame.pack(fill=tk.BOTH, expand=True)

        self.status_text = tk.Text(
            status_frame,
            height=10,
            width=60,
            font=("Consolas", 9),
            state=tk.DISABLED,
            wrap=tk.WORD,
        )
        scrollbar = ttk.Scrollbar(
            status_frame, orient=tk.VERTICAL, command=self.status_text.yview
        )
        self.status_text.configure(yscrollcommand=scrollbar.set)
        self.status_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # --------------------------------------------------------
    # 로직
    # --------------------------------------------------------

    def _load_current_name(self):
        """main.c에서 현재 DEVICE_NAME을 읽어온다."""
        try:
            with open(MAIN_C_PATH, "r", encoding="utf-8") as f:
                content = f.read()
            match = re.search(r'#define\s+DEVICE_NAME\s+"([^"]*)"', content)
            if match:
                self.name_var.set(match.group(1))
        except FileNotFoundError:
            self._log("main.c를 찾을 수 없습니다: " + MAIN_C_PATH)

    def _on_name_changed(self, *_args):
        length = len(self.name_var.get())
        self.char_label.config(text=f"{length}/20")

    def _log(self, message: str):
        self.status_text.config(state=tk.NORMAL)
        self.status_text.insert(tk.END, message + "\n")
        self.status_text.see(tk.END)
        self.status_text.config(state=tk.DISABLED)

    def _clear_log(self):
        self.status_text.config(state=tk.NORMAL)
        self.status_text.delete("1.0", tk.END)
        self.status_text.config(state=tk.DISABLED)

    def _set_building(self, building: bool):
        if building:
            self.build_btn.config(state=tk.DISABLED, text="빌드 중...")
            self.name_entry.config(state=tk.DISABLED)
        else:
            self.build_btn.config(state=tk.NORMAL, text="HEX 파일 생성")
            self.name_entry.config(state=tk.NORMAL)

    def _on_build_click(self):
        name = self.name_var.get().strip()

        if not name:
            messagebox.showwarning("입력 오류", "디바이스 이름을 입력해주세요.")
            return

        if len(name) > 20:
            messagebox.showwarning(
                "입력 오류", "이름은 20자 이하로 입력해주세요."
            )
            return

        self._clear_log()
        self._set_building(True)

        thread = threading.Thread(target=self._run_build, args=(name,), daemon=True)
        thread.start()

    def _run_build(self, name: str):
        try:
            # 1) DEVICE_NAME 변경
            self.root.after(0, self._log, f'[1/3] DEVICE_NAME을 "{name}"으로 변경 중...')
            update_device_name(name)
            self.root.after(0, self._log, "      완료.")

            # 2) 빌드
            self.root.after(0, self._log, "[2/3] 펌웨어 빌드 중... (수십 초 소요)")
            success, output = build_hex()

            if not success:
                self.root.after(0, self._log, "빌드 실패:\n" + output)
                self.root.after(0, self._set_building, False)
                return

            self.root.after(0, self._log, "      빌드 성공!")

            # 3) HEX 파일 저장
            self.root.after(0, self._log, "[3/3] HEX 파일 저장...")
            dest = os.path.join(SCRIPT_DIR, f"{name}.hex")
            shutil.copy2(HEX_OUTPUT, dest)

            self.root.after(
                0, self._log,
                f"\n  HEX 파일 생성 완료!\n  저장 위치: {dest}"
            )
            self.root.after(
                0, messagebox.showinfo,
                "완료",
                f"HEX 파일이 생성되었습니다.\n\n{dest}",
            )
        except Exception as e:
            self.root.after(0, self._log, f"오류 발생: {e}")
        finally:
            self.root.after(0, self._set_building, False)


if __name__ == "__main__":
    root = tk.Tk()
    app = BeaconHexBuilderApp(root)
    root.mainloop()
