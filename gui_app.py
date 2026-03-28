import tkinter as tk
from tkinter import messagebox
import json
import os

# === НАСТРОЙКА ВОПРОСОВ ===
# Здесь вы можете менять вопросы для вашей анкеты
QUESTIONS = [
    {
        "id": "name",
        "question": "Как вас зовут?",
        "type": "text"
    },
    {
        "id": "age",
        "question": "Сколько вам лет?",
        "type": "text"
    },
    {
        "id": "language",
        "question": "Ваш любимый язык программирования?",
        "type": "choice",
        "options": ["Python", "JavaScript", "C++", "Java", "Никакой"]
    },
    {
        "id": "experience",
        "question": "Ваш опыт программирования?",
        "type": "choice",
        "options": ["Меньше года", "1-3 года", "Больше 3 лет", "Не программирую"]
    }
]

class SurveyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Анкета")
        self.root.geometry("450x600")
        self.root.configure(padx=20, pady=20)

        # Словарь для хранения переменных, привязанных к интерфейсу
        self.answers = {} 

        self.create_widgets()

    def create_widgets(self):
        # Заголовок
        title_label = tk.Label(self.root, text="Пожалуйста, заполните анкету", font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 20))

        # Создаем поля интерфейса для каждого вопроса
        for q in QUESTIONS:
            # Текст вопроса
            lbl = tk.Label(self.root, text=q["question"], font=("Arial", 11), justify="left")
            lbl.pack(anchor="w", pady=(10, 5))

            if q["type"] == "text":
                # Поле для ввода текста (ввод с клавиатуры)
                var = tk.StringVar()
                entry = tk.Entry(self.root, textvariable=var, font=("Arial", 11), width=40)
                entry.pack(anchor="w")
                self.answers[q["id"]] = var

            elif q["type"] == "choice":
                # Варианты ответов (Radiobuttons - выбор одного из)
                var = tk.StringVar()
                var.set("") # По умолчанию ничего не выбрано
                for option in q["options"]:
                    rb = tk.Radiobutton(self.root, text=option, variable=var, value=option, font=("Arial", 10))
                    rb.pack(anchor="w")
                self.answers[q["id"]] = var

        # Кнопка сохранить
        submit_btn = tk.Button(self.root, text="Сохранить ответы", font=("Arial", 12, "bold"), bg="#4CAF50", fg="white", command=self.save_answers)
        submit_btn.pack(pady=30, fill="x")

    def save_answers(self):
        # Собираем данные из всех полей ввода
        result = {}
        for q_id, var in self.answers.items():
            value = var.get().strip()
            if not value:
                messagebox.showwarning("Внимание", "Пожалуйста, ответьте на все вопросы!")
                return
            
            # Специальная проверка для поля имени
            if q_id == "name":
                # Убираем пробелы и дефисы для проверки, чтобы разрешить двойные имена (например Анна-Мария)
                clean_name = value.replace(" ", "").replace("-", "")
                # .isalpha() проверяет, что в строке остались ТОЛЬКО буквы
                if not clean_name.isalpha():
                    messagebox.showwarning("Ошибка ввода", "Имя должно состоять только из букв (допускаются пробелы и дефисы)!")
                    return
                # Проверка на адекватную длину
                if len(value) < 2:
                    messagebox.showwarning("Ошибка ввода", "Имя слишком короткое!")
                    return

            # Специальная проверка для поля возраста
            elif q_id == "age":
                # Проверяем, что введенная строка состоит только из цифр
                if not value.isdigit():
                    messagebox.showwarning("Ошибка ввода", "Возраст должен быть целым числом (без букв, пробелов и знаков)!")
                    return
                
                # Проверяем диапазон
                if not (1 <= int(value) <= 150):
                    messagebox.showwarning("Ошибка ввода", "Пожалуйста, укажите реальный возраст (от 1 до 150 лет)!")
                    return

            result[q_id] = value
        
        # Название файла для сохранения
        filename = "answers.json"
        
        # Читаем старые ответы, если файл уже существует (чтобы накапливать статистику)
        all_data = []
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    all_data = json.load(f)
            except json.JSONDecodeError:
                all_data = []

        # Добавляем новую анкету
        all_data.append(result)

        # Записываем всё обратно в файл JSON
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(all_data, f, ensure_ascii=False, indent=4)

        # Показываем сообщение об успехе и закрываем окно
        messagebox.showinfo("Успех!", "Ваши ответы успешно сохранены в файл answers.json")
        self.root.destroy() 

if __name__ == "__main__":
    # Запуск графического приложения
    root = tk.Tk()
    app = SurveyApp(root)
    root.mainloop()
