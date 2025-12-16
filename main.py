import streamlit as st
from fuzzy_logic import DiagnosticBrain

st.set_page_config(page_title="ГІС: Повна Діагностика", layout="wide")
st.title("🔎 Гібридна Експертна Система")
st.markdown("---")


@st.cache_resource
def get_brain():
    return DiagnosticBrain()


brain = get_brain()

# ================= ЛІВА ПАНЕЛЬ (ВВЕДЕННЯ) =================
with st.sidebar:
    st.header("🛠 Введіть параметри")

    with st.expander("1. Температурні датчики", expanded=True):
        t_cpu = st.slider("CPU Temp (°C)", 20, 110, 45)
        t_gpu = st.slider("GPU Temp (°C)", 30, 110, 40)

        case_opt = st.selectbox(
            "На дотик корпус:",
            ["Холодний/Теплий (Норма)", "Дуже теплий", "Пече руки (Гарячий)"],
            index=0)

    with st.expander("2. Акустика (Шуми) і Індикація", expanded=True):
        noise_fan_opt = st.selectbox("Шум Кулера", ["Тихий", "Гучний гул", "Скрегіт"], index=0)
        noise_hdd_opt = st.selectbox("Шум Диска (HDD)", ["Тихий", "Клацання", "Скрегіт"], index=0)

        hdd_led_opt = st.selectbox(
            "Індикатор HDD (LED)",
            ["Вимк/Блимає (Норма)", "Горить постійно (Завис)"],
            index=0
        )

    with st.expander("3. Система та Екран", expanded=True):
        boot_time = st.slider("Час завантаження (сек)", 5, 300, 20)
        visual_opt = st.selectbox("Екран", ["Норма", "Артефакти", "Чорний екран"], index=0)

        app_stab_opt = st.selectbox(
            "Робота програм",
            ["Стабільно", "Гальмує/Лаги", "Вилітають/Краш"],
            index=0
        )

    with st.expander("4. Помилки та BIOS", expanded=True):
        bsod_opt = st.selectbox("BSOD (Синій екран)", ["Немає", "Driver Error", "Memory Management"], index=0)
        bios_opt = st.selectbox("Сигнали BIOS", ["1 пік (ОК)", "Короткі піки", "Довгі/Серія"], index=0)

    st.markdown("###")
    btn_start = st.button("🚀 ЗАПУСТИТИ АНАЛІЗ", type="primary")

# ================= ПРАВА ПАНЕЛЬ (РЕЗУЛЬТАТИ) =================
if btn_start:
    st.header("📊 Результати діагностики")

    # 1. Мапінг текстових даних у числа (0-10) для фаззі-логіки
    map_generic = {
        # Шум / Стан
        "Тихий": 1, "Гучний гул": 6, "Скрегіт": 9,
        "Норма": 1, "Артефакти": 6, "Чорний екран": 9,
        # Корпус
        "Холодний/Теплий (Норма)": 2, "Дуже теплий": 6, "Пече руки (Гарячий)": 9,
        # LED
        "Вимк/Блимає (Норма)": 2, "Горить постійно (Завис)": 9,
        # Програми
        "Стабільно": 1, "Гальмує/Лаги": 6, "Вилітають/Краш": 9
    }
    map_fan = {"Тихий": 1, "Гучний гул": 6, "Скрегіт": 9}
    map_hdd = {"Тихий": 1, "Клацання": 6, "Скрегіт": 9}
    map_vis = {"Норма": 1, "Артефакти": 6, "Чорний екран": 9}
    map_bsod = {"Немає": 1, "Driver Error": 5, "Memory Management": 9}
    map_bios = {"1 пік (ОК)": 1, "Короткі піки": 5, "Довгі/Серія": 9}

    inputs = {
        't_cpu': t_cpu,
        't_gpu': t_gpu,
        'fan_noise': map_fan[noise_fan_opt],
        'hdd_noise': map_hdd[noise_hdd_opt],
        'boot_time': boot_time,
        'visual': map_vis[visual_opt],
        'bsod': map_bsod[bsod_opt],
        'bios': map_bios[bios_opt],
        'case_touch': map_generic[case_opt],
        'hdd_led': map_generic[hdd_led_opt],
        'app_stability': map_generic[app_stab_opt]
    }

    # 2. Розрахунок
    res = brain.calculate(inputs)

    if res['status'] == 'success':
        col1, col2 = st.columns(2)


        # Функція для відображення картки
        def show_card(column, title, risk, icon):
            with column:
                st.subheader(f"{icon} {title}")
                st.progress(int(risk))
                st.caption(f"Ризик: {risk:.1f}%")
                if risk > 60:
                    st.error("КРИТИЧНА ПОЛОМКА!")
                elif risk > 30:
                    st.warning("Потрібна увага.")
                else:
                    st.success("Все в нормі.")
                st.markdown("---")


        show_card(col1, "Охолодження", res['cooling'], "❄️")
        show_card(col2, "Відеосистема", res['gpu'], "📺")
        show_card(col1, "Жорсткий диск", res['hdd'], "💾")
        show_card(col2, "Опер. пам'ять", res['ram'], "🧠")

        # Блок пояснень (ДИНАМІЧНИЙ)
        with st.expander("ℹ️ Детальний звіт (Лог спрацювання правил)"):
            st.write("Перевірка бази знань (32 правила)...")

            if res['logs']:
                for log in res['logs']:
                    if "🔴" in log:
                        st.error(log)
                    elif "🟠" in log:
                        st.warning(log)
                    elif "🟢" in log:
                        st.success(log)
                    else:
                        st.info(log)
            else:
                st.info("Специфічних правил не активовано.")

    else:
        st.error(f"Помилка: {res['message']}")
else:
    st.info("👈 Заповніть дані зліва та натисніть кнопку 'Запустити аналіз'.")