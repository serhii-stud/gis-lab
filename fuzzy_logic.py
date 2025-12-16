import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl


class DiagnosticBrain:
    def __init__(self):
        # =========================================
        # 1. ВХІДНІ ЗМІННІ
        # =========================================
        self.temp_cpu = ctrl.Antecedent(np.arange(20, 111, 1), 'temp_cpu')
        self.temp_gpu = ctrl.Antecedent(np.arange(30, 111, 1), 'temp_gpu')
        self.fan_noise = ctrl.Antecedent(np.arange(0, 11, 1), 'fan_noise')
        self.hdd_noise = ctrl.Antecedent(np.arange(0, 11, 1), 'hdd_noise')
        self.boot_time = ctrl.Antecedent(np.arange(0, 301, 1), 'boot_time')
        self.visual_state = ctrl.Antecedent(np.arange(0, 11, 1), 'visual_state')
        self.bios_beep = ctrl.Antecedent(np.arange(0, 11, 1), 'bios_beep')
        self.bsod_code = ctrl.Antecedent(np.arange(0, 11, 1), 'bsod_code')
        self.case_touch = ctrl.Antecedent(np.arange(0, 11, 1), 'case_touch')  # 0=Холодний, 10=Пече
        self.hdd_led = ctrl.Antecedent(np.arange(0, 11, 1), 'hdd_led')  # 0=Вимк, 10=Горить постійно
        self.app_stability = ctrl.Antecedent(np.arange(0, 11, 1), 'app_stability')  # 0=ОК, 10=Вилітає

        # =========================================
        # 2. ВИХІДНІ ЗМІННІ
        # =========================================
        self.risk_cooling = ctrl.Consequent(np.arange(0, 101, 1), 'risk_cooling')
        self.risk_gpu = ctrl.Consequent(np.arange(0, 101, 1), 'risk_gpu')
        self.risk_hdd = ctrl.Consequent(np.arange(0, 101, 1), 'risk_hdd')
        self.risk_ram = ctrl.Consequent(np.arange(0, 101, 1), 'risk_ram')

        # =========================================
        # 3. НАЛАШТУВАННЯ ФУНКЦІЙ (MF)
        # =========================================
        # Temp
        self.temp_cpu['norm'] = fuzz.zmf(self.temp_cpu.universe, 50, 70)
        self.temp_cpu['high'] = fuzz.trimf(self.temp_cpu.universe, [60, 75, 90])
        self.temp_cpu['crit'] = fuzz.smf(self.temp_cpu.universe, 85, 100)

        self.temp_gpu['norm'] = fuzz.zmf(self.temp_gpu.universe, 60, 80)
        self.temp_gpu['high'] = fuzz.trimf(self.temp_gpu.universe, [70, 90, 100])
        self.temp_gpu['crit'] = fuzz.smf(self.temp_gpu.universe, 95, 110)

        # Нагрів корпусу (0-10)
        self.case_touch['low'] = fuzz.zmf(self.case_touch.universe, 1, 4)  # Холодний
        self.case_touch['medium'] = fuzz.gaussmf(self.case_touch.universe, 6, 1.5)  # Теплий
        self.case_touch['high'] = fuzz.smf(self.case_touch.universe, 7, 10)

        # Noise
        for noise in [self.fan_noise, self.hdd_noise]:
            noise['quiet'] = fuzz.zmf(noise.universe, 1, 4)
            noise['loud'] = fuzz.gaussmf(noise.universe, 6, 1.5)
            noise['grind'] = fuzz.smf(noise.universe, 7, 10)

        # Time
        self.boot_time['fast'] = fuzz.zmf(self.boot_time.universe, 15, 40)
        self.boot_time['norm'] = fuzz.trimf(self.boot_time.universe, [20, 50, 90])
        self.boot_time['slow'] = fuzz.smf(self.boot_time.universe, 60, 300)

        # Індикатор HDD (0-10)
        # Для LED логіка інша: блимання (середина) це добре, постійне світло (max) - погано
        self.hdd_led['off'] = fuzz.trimf(self.hdd_led.universe, [0, 0, 3])
        self.hdd_led['blink'] = fuzz.trimf(self.hdd_led.universe, [2, 5, 8])  # Нормальна робота
        self.hdd_led['solid'] = fuzz.trimf(self.hdd_led.universe, [7, 10, 10])

        # Стабільність програм (0-10)
        self.app_stability['low'] = fuzz.zmf(self.app_stability.universe, 1, 4)  # Стабільно (ризик low)
        self.app_stability['medium'] = fuzz.gaussmf(self.app_stability.universe, 6, 1.5)  # Лаги/Гальма
        self.app_stability['high'] = fuzz.smf(self.app_stability.universe, 7, 10)

        # Visual
        self.visual_state['ok'] = fuzz.trimf(self.visual_state.universe, [0, 0, 3])
        self.visual_state['artifacts'] = fuzz.trimf(self.visual_state.universe, [4, 6, 8])
        self.visual_state['black'] = fuzz.trimf(self.visual_state.universe, [8, 10, 10])

        # BIOS & BSOD
        self.bios_beep['none'] = fuzz.trimf(self.bios_beep.universe, [0, 0, 3])
        self.bios_beep['short'] = fuzz.trimf(self.bios_beep.universe, [3, 5, 7])
        self.bios_beep['critical'] = fuzz.trimf(self.bios_beep.universe, [7, 10, 10])

        self.bsod_code['none'] = fuzz.trimf(self.bsod_code.universe, [0, 0, 3])
        self.bsod_code['driver'] = fuzz.trimf(self.bsod_code.universe, [3, 5, 7])
        self.bsod_code['memory'] = fuzz.trimf(self.bsod_code.universe, [7, 10, 10])

        # Risks
        for risk in [self.risk_cooling, self.risk_gpu, self.risk_hdd, self.risk_ram]:
            risk['low'] = fuzz.trimf(risk.universe, [0, 0, 40])
            risk['medium'] = fuzz.trimf(risk.universe, [30, 50, 70])
            risk['high'] = fuzz.trimf(risk.universe, [60, 100, 100])

        # =========================================
        # 4. БАЗА ПРАВИЛ (32 Правила)
        # =========================================
        self.rules = [
            # Cooling
            ctrl.Rule(self.temp_cpu['crit'] & self.fan_noise['quiet'], self.risk_cooling['high']),
            ctrl.Rule(self.temp_cpu['high'] & self.fan_noise['loud'], self.risk_cooling['medium']),
            ctrl.Rule(self.fan_noise['grind'], self.risk_cooling['high']),
            ctrl.Rule(self.temp_cpu['high'] & self.fan_noise['quiet'], self.risk_cooling['high']),
            ctrl.Rule(self.case_touch['high'] & self.fan_noise['loud'], self.risk_cooling['high']),

            # GPU
            ctrl.Rule(self.visual_state['artifacts'] | self.temp_gpu['crit'], self.risk_gpu['high']),
            ctrl.Rule(self.visual_state['black'] & self.bios_beep['critical'], self.risk_gpu['high']),
            ctrl.Rule(self.visual_state['black'] & self.fan_noise['quiet'], self.risk_gpu['high']),

            # HDD
            ctrl.Rule(self.hdd_noise['grind'], self.risk_hdd['high']),
            ctrl.Rule(self.hdd_noise['loud'] & self.boot_time['slow'], self.risk_hdd['high']),
            ctrl.Rule(self.boot_time['slow'], self.risk_hdd['medium']),
            ctrl.Rule(self.hdd_noise['quiet'] & self.boot_time['fast'], self.risk_hdd['low']),
            ctrl.Rule(self.bsod_code['driver'], self.risk_hdd['medium']),
            ctrl.Rule(self.app_stability['medium'] & self.hdd_led['solid'], self.risk_hdd['high']),
            ctrl.Rule(self.boot_time['slow'] & self.hdd_led['solid'], self.risk_hdd['high']),

            # RAM
            ctrl.Rule(self.bsod_code['memory'], self.risk_ram['high']),
            ctrl.Rule(self.bios_beep['critical'], self.risk_ram['high']),
            ctrl.Rule(self.boot_time['slow'] & self.bsod_code['none'], self.risk_ram['medium']),
            ctrl.Rule(self.app_stability['high'] & self.bsod_code['driver'], self.risk_ram['medium']),

            # Complex
            ctrl.Rule(self.temp_cpu['high'] & self.temp_gpu['high'], self.risk_cooling['high']),
            ctrl.Rule(self.visual_state['artifacts'] & self.temp_gpu['norm'], self.risk_ram['medium']),
            ctrl.Rule(self.visual_state['black'] & self.bios_beep['none'], self.risk_ram['medium']),
            ctrl.Rule(self.boot_time['slow'] & self.fan_noise['grind'], self.risk_cooling['high']),
            ctrl.Rule(self.visual_state['black'] & self.hdd_led['blink'], self.risk_gpu['medium']),

            # Norm Rules (щоб уникнути помилок)
            ctrl.Rule(self.temp_cpu['norm'], self.risk_cooling['low']),
            ctrl.Rule(self.temp_gpu['norm'] & self.visual_state['ok'], self.risk_gpu['low']),
            ctrl.Rule(self.hdd_noise['quiet'], self.risk_hdd['low']),
            ctrl.Rule(self.bios_beep['none'], self.risk_ram['low']),
            ctrl.Rule(self.visual_state['ok'], self.risk_gpu['low']),
            ctrl.Rule(self.fan_noise['quiet'], self.risk_cooling['low']),
            ctrl.Rule(self.bsod_code['none'], self.risk_ram['low']),


            ctrl.Rule(self.temp_gpu['high'] & self.visual_state['ok'], self.risk_gpu['medium']),
            ctrl.Rule(self.boot_time['fast'] & self.bsod_code['none'], self.risk_hdd['low']),
            ctrl.Rule(self.temp_cpu['norm'] & self.fan_noise['loud'], self.risk_cooling['medium']),
            ctrl.Rule(self.bios_beep['short'] & self.visual_state['black'], self.risk_gpu['high']),
            ctrl.Rule(self.temp_cpu['high'] & self.boot_time['slow'], self.risk_cooling['high']),
            ctrl.Rule(self.boot_time['fast'] & self.hdd_noise['grind'], self.risk_hdd['high']),
        ]

        self.ctrl_system = ctrl.ControlSystem(self.rules)
        self.simulation = ctrl.ControlSystemSimulation(self.ctrl_system)

    def _mu(self, variable, term, value):
        return fuzz.interp_membership(variable.universe, variable[term].mf, value)

    def _get_active_rules(self, inputs):
        """Логування для всіх 32 правил"""
        logs = []

        # --- Кешування значень належності (для читабельності) ---
        # CPU
        t_cpu_crit = self._mu(self.temp_cpu, 'crit', inputs['t_cpu'])
        t_cpu_high = self._mu(self.temp_cpu, 'high', inputs['t_cpu'])
        t_cpu_norm = self._mu(self.temp_cpu, 'norm', inputs['t_cpu'])
        # GPU
        t_gpu_crit = self._mu(self.temp_gpu, 'crit', inputs['t_gpu'])
        t_gpu_high = self._mu(self.temp_gpu, 'high', inputs['t_gpu'])
        t_gpu_norm = self._mu(self.temp_gpu, 'norm', inputs['t_gpu'])
        # Touch
        case_high = self._mu(self.case_touch, 'high', inputs['case_touch'])
        case_low = self._mu(self.case_touch, 'low', inputs['case_touch'])
        # Fan
        fan_low = self._mu(self.fan_noise, 'quiet', inputs['fan_noise'])
        fan_med = self._mu(self.fan_noise, 'loud', inputs['fan_noise'])
        fan_high = self._mu(self.fan_noise, 'grind', inputs['fan_noise'])
        # HDD Noise
        hdd_n_low = self._mu(self.hdd_noise, 'quiet', inputs['hdd_noise'])
        hdd_n_med = self._mu(self.hdd_noise, 'loud', inputs['hdd_noise'])
        hdd_n_high = self._mu(self.hdd_noise, 'grind', inputs['hdd_noise'])
        # HDD LED
        led_blink = self._mu(self.hdd_led, 'blink', inputs['hdd_led'])
        led_solid = self._mu(self.hdd_led, 'solid', inputs['hdd_led'])
        # Boot
        boot_fast = self._mu(self.boot_time, 'fast', inputs['boot_time'])
        boot_slow = self._mu(self.boot_time, 'slow', inputs['boot_time'])
        # Visual
        vis_low = self._mu(self.visual_state, 'ok', inputs['visual'])
        vis_med = self._mu(self.visual_state, 'artifacts', inputs['visual'])
        vis_high = self._mu(self.visual_state, 'black', inputs['visual'])
        # App
        app_low = self._mu(self.app_stability, 'low', inputs['app_stability'])
        app_med = self._mu(self.app_stability, 'medium', inputs['app_stability'])
        app_high = self._mu(self.app_stability, 'high', inputs['app_stability'])
        # BIOS
        bio_low = self._mu(self.bios_beep, 'none', inputs['bios'])
        bio_med = self._mu(self.bios_beep, 'short', inputs['bios'])
        bio_high = self._mu(self.bios_beep, 'critical', inputs['bios'])
        # BSOD
        bsod_low = self._mu(self.bsod_code, 'none', inputs['bsod'])
        bsod_med = self._mu(self.bsod_code, 'driver', inputs['bsod'])
        bsod_high = self._mu(self.bsod_code, 'memory', inputs['bsod'])

        # --- ПЕРЕВІРКА ПРАВИЛ (1-32) ---

        # 1. T_Crit + Quiet
        s = min(t_cpu_crit, fan_low);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Критична T° + Тиша -> Відмова кулера")

        # 2. T_High + Loud
        s = min(t_cpu_high, fan_med);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Висока T° + Гул -> Забруднення пилом")

        # 3. Grind
        s = fan_high;
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Скрегіт кулера -> Механічна поломка")

        # 4. T_High + Quiet
        s = min(t_cpu_high, fan_low);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Висока T° + Тиша -> Проблема живлення кулера")

        # 5. Case_Hot + Loud (🟢 НОВЕ)
        s = min(case_high, fan_med);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Корпус пече + Гул -> Висохла термопаста")

        # 6. Artf OR T_Crit
        s = max(vis_med, t_gpu_crit);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Артефакти або Перегрів GPU -> Відмова відеокарти")

        # 7. Black + Beep_Crit
        s = min(vis_high, bio_high);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Чорний екран + 1 довгий 2 коротких -> Відвал чіпа")

        # 8. Black + Fan_Quiet
        s = min(vis_high, fan_low);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Чорний екран + Тиша -> Відмова мат. плати")

        # 9. Crash + Artifacts (🟢 НОВЕ)
        s = min(app_high, vis_med);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Вильоти програм + Артефакти -> Збій драйвера GPU")

        # 10. HDD Grind
        s = hdd_n_high;
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Скрегіт диска -> Фізичне руйнування HDD")

        # 11. Click + Slow
        s = min(hdd_n_med, boot_slow);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Клацання + Повільний старт -> Знос диска")

        # 12. Slow boot
        s = boot_slow;
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Дуже повільне завантаження -> Проблема HDD/SSD")

        # 13. OK state
        s = min(hdd_n_low, boot_fast);
        if s > 0: logs.append(f"🟢 (Вага {s:.2f}) Диск працює нормально")

        # 14. Driver BSOD
        s = bsod_med;
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) BSOD Driver Error -> Конфлікт драйверів/Диска")

        # 15. Lag + LED Solid (🟢 НОВЕ)
        s = min(app_med, led_solid);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Лаги + LED горить -> Bad Sectors на диску")

        # 16. Slow + LED Solid (🟢 НОВЕ)
        s = min(boot_slow, led_solid);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Повільний старт + LED горить -> Помилка читання HDD")

        # 17. Memory BSOD
        s = bsod_high;
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) BSOD Memory_Management -> Дефект планки RAM")

        # 18. 3 Long Beeps
        s = bio_high;
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Критичні сигнали BIOS -> Помилка RAM")

        # 19. Slow + No BSOD
        s = min(boot_slow, bsod_low);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Повільна робота без помилок -> Нестача RAM")

        # 20. Crash + No BSOD (🟢 НОВЕ)
        s = min(app_high, bsod_low);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Вильоти програм -> Переповнення RAM")

        # 21. Global Heat
        s = min(t_cpu_high, t_gpu_high);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Перегрів CPU та GPU -> Загальна проблема охолодження")

        # 22. Artf + Cold GPU
        s = min(vis_med, t_gpu_norm);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Артефакти на холодному GPU -> Помилка відеопам'яті")

        # 23. Black + No Beep
        s = min(vis_high, bio_low);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Чорний екран без звуків -> RAM або Міст")

        # 24. Slow + Grind
        s = min(boot_slow, fan_high);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Гальмування + Скрегіт -> Троттлінг через перегрів")

        # 25. Black + LED Blink (🟢 НОВЕ)
        s = min(vis_high, led_blink);
        if s > 0: logs.append(f"🟠 (Вага {s:.2f}) Екран чорний, диск працює -> Шлейф матриці")

        # 26. CPU Norm
        s = t_cpu_norm;
        if s > 0: logs.append(f"🟢 (Вага {s:.2f}) Температура CPU в нормі")

        # 27. GPU Norm
        s = min(t_gpu_norm, vis_low);
        if s > 0: logs.append(f"🟢 (Вага {s:.2f}) Відеосистема в нормі")

        # 28. LED OK (🟢 НОВЕ)
        s = led_blink;
        if s > 0: logs.append(f"🟢 (Вага {s:.2f}) Індикація диска в нормі")

        # 29. Apps OK (🟢 НОВЕ)
        s = app_low;
        if s > 0: logs.append(f"🟢 (Вага {s:.2f}) Програми працюють стабільно")

        # 30. Case OK (🟢 НОВЕ)
        s = case_low;
        if s > 0: logs.append(f"🟢 (Вага {s:.2f}) Корпус холодний")

        # 31. BIOS Short + Black
        s = min(bio_med, vis_high);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Короткі сигнали + Чорний екран -> Помилка ініціалізації")

        # 32. Fan Quiet + CPU High
        s = min(fan_low, t_cpu_high);
        if s > 0: logs.append(f"🔴 (Вага {s:.2f}) Тиша при нагріві -> Не працює керування кулером")

        return logs

    def calculate(self, inputs):
        """
        Метод приймає словник inputs і розраховує ризики.
        """
        try:
            # Розпаковка даних зі словника
            self.simulation.input['temp_cpu'] = inputs['t_cpu']
            self.simulation.input['temp_gpu'] = inputs['t_gpu']
            self.simulation.input['fan_noise'] = inputs['fan_noise']
            self.simulation.input['hdd_noise'] = inputs['hdd_noise']
            self.simulation.input['boot_time'] = inputs['boot_time']
            self.simulation.input['visual_state'] = inputs['visual']
            self.simulation.input['bios_beep'] = inputs['bios']
            self.simulation.input['bsod_code'] = inputs['bsod']
            self.simulation.input['case_touch'] = inputs['case_touch']
            self.simulation.input['hdd_led'] = inputs['hdd_led']
            self.simulation.input['app_stability'] = inputs['app_stability']

            self.simulation.compute()

            logs = self._get_active_rules(inputs)

            return {
                "cooling": self.simulation.output.get('risk_cooling', 0),
                "gpu": self.simulation.output.get('risk_gpu', 0),
                "hdd": self.simulation.output.get('risk_hdd', 0),
                "ram": self.simulation.output.get('risk_ram', 0),
                "logs": logs,
                "status": "success"
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}