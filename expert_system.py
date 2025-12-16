import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# === 1. ВИЗНАЧЕННЯ ВХІДНИХ ЗМІННИХ (ANTECEDENTS) ===
# Температура CPU: 20-110 градусів (згідно зі звітом)
temp_cpu = ctrl.Antecedent(np.arange(20, 111, 1), 'temp_cpu')
# Температура GPU: 30-110 градусів
temp_gpu = ctrl.Antecedent(np.arange(30, 111, 1), 'temp_gpu')

# Лінгвістичні змінні ми мапимо на умовну шкалу 0..10
# 0-3: Тихий/Норма, 4-7: Гучний/Артефакти, 8-10: Скрегіт/Відмова
fan_noise = ctrl.Antecedent(np.arange(0, 11, 1), 'fan_noise')
hdd_noise = ctrl.Antecedent(np.arange(0, 11, 1), 'hdd_noise')
boot_time = ctrl.Antecedent(np.arange(0, 301, 1), 'boot_time') # сек
visual_state = ctrl.Antecedent(np.arange(0, 11, 1), 'visual_state') # 0-OK, 10-BlackScreen

# === 2. ВИЗНАЧЕННЯ ВИХІДНИХ ЗМІННИХ (CONSEQUENTS) ===
# Ризик поломки у % (0-100)
risk_fan = ctrl.Consequent(np.arange(0, 101, 1), 'risk_fan')
risk_hdd = ctrl.Consequent(np.arange(0, 101, 1), 'risk_hdd')
risk_gpu = ctrl.Consequent(np.arange(0, 101, 1), 'risk_gpu')

# === 3. ФУНКЦІЇ НАЛЕЖНОСТІ (MEMBERSHIP FUNCTIONS) ===

# --- Температура CPU (Як у вашому звіті) ---
temp_cpu['norm'] = fuzz.zmf(temp_cpu.universe, 50, 70)      # Норма до 60
temp_cpu['high'] = fuzz.trimf(temp_cpu.universe, [60, 75, 90]) # Висока пік на 75
temp_cpu['crit'] = fuzz.smf(temp_cpu.universe, 85, 100)     # Критична > 85

# --- Температура GPU ---
temp_gpu['norm'] = fuzz.zmf(temp_gpu.universe, 60, 80)
temp_gpu['high'] = fuzz.trimf(temp_gpu.universe, [70, 90, 100])
temp_gpu['crit'] = fuzz.smf(temp_gpu.universe, 95, 110)

# --- Шум Кулера (Шкала 0-10) ---
fan_noise['quiet'] = fuzz.zmf(fan_noise.universe, 1, 4)     # Тихий
fan_noise['loud'] = fuzz.gaussmf(fan_noise.universe, 5, 1.5) # Гучний гул
fan_noise['grind'] = fuzz.smf(fan_noise.universe, 7, 10)    # Скрегіт

# --- Візуальний стан (Шкала 0-10) ---
visual_state['ok'] = fuzz.trimf(visual_state.universe, [0, 0, 3])
visual_state['artifacts'] = fuzz.trimf(visual_state.universe, [4, 6, 8]) # Артефакти
visual_state['black_screen'] = fuzz.trimf(visual_state.universe, [8, 10, 10]) # Чорний екран

# --- Ризики (Вихід) ---
# Для всіх ризиків однакова логіка: Низький, Середній, Високий
for risk in [risk_fan, risk_hdd, risk_gpu]:
    risk['low'] = fuzz.trimf(risk.universe, [0, 0, 40])
    risk['medium'] = fuzz.trimf(risk.universe, [30, 50, 70])
    risk['high'] = fuzz.trimf(risk.universe, [60, 100, 100])

# === 4. БАЗА ПРАВИЛ (Згідно з Додатком А) ===
# Тут ми кодуємо вашу логіку. Я візьму основні правила для прикладу.

# Група: Охолодження
rule1 = ctrl.Rule(temp_cpu['crit'] & fan_noise['quiet'], risk_fan['high']) # Гріється, але тихо -> кулер стоїть
rule2 = ctrl.Rule(temp_cpu['high'] & fan_noise['loud'], risk_fan['medium']) # Гріється і гуде -> пил (ризик поломки середній, але треба чистка)
rule3 = ctrl.Rule(temp_cpu['norm'] & fan_noise['grind'], risk_fan['medium']) # Холодний, але тріщить -> підшипник

# Група: GPU
rule4 = ctrl.Rule(visual_state['artifacts'] & temp_gpu['high'], risk_gpu['high']) # Артефакти + гріється
rule5 = ctrl.Rule(visual_state['black_screen'], risk_gpu['high']) # Чорний екран -> високий ризик

# Створення системи керування
system_ctrl = ctrl.ControlSystem([rule1, rule2, rule3, rule4, rule5])
simulation = ctrl.ControlSystemSimulation(system_ctrl)

print("Логічне ядро успішно ініціалізовано!")