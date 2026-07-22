"""
=====================================================================
Dynamic Compaction Design Calculator
โปรแกรมคำนวณออกแบบการบดอัดดินด้วยวิธีพลศาสตร์ (Dynamic Compaction)
พัฒนาโดยอ้างอิงสูตรจากเอกสารประกอบการสอน 020323304 Ground Improvement
=====================================================================
วิธีรัน:
    pip install streamlit plotly
    streamlit run dynamic_compaction_app.py
"""

import math
import streamlit as st
import plotly.graph_objects as go
import numpy as np
import pandas as pd

# ---------------------------------------------------------------
# ค่าคงที่และฐานข้อมูลดิน (อ้างอิงตารางในเอกสาร)
# ---------------------------------------------------------------
G = 9.81  # แรงโน้มถ่วง (m/s^2) ใช้แปลงหน่วย ton-m -> kJ

# ตาราง 2.2 : ค่า n (nc) ตามชนิดดิน (สไลด์หน้า 14)
NC_TABLE = {
    "ดินทุกประเภท (ค่าทั่วไป - Leonard & คณะ 1980)": 0.50,
    "ดินระบายน้ำได้ดี-กรวด (ความอิ่มตัวสูง)": 0.50,
    "ดินระบายน้ำได้ดี-กรวด (ความอิ่มตัวต่ำ)": 0.55,
    "ดินกึ่งระบายน้ำ-ทราย PI<8 (ความอิ่มตัวสูง)": 0.375,
    "ดินกึ่งระบายน้ำ-ทราย PI<8 (ความอิ่มตัวต่ำ)": 0.45,
    "ดินมีน้ำ-ดินเหนียว PI>8 (ความอิ่มตัวต่ำ)": 0.375,
    "ทรายละเอียด (Qian 1987)": 0.65,
    "ดินเหนียว (Qian 1987)": 0.66,
    "ดินลมหอบ Loess (Qian 1987)": 0.55,
    "ทรายปนตะกอนทราย (Van Impe 1994)": 0.65,
    "ทรายปนดินเหนียว (Van Impe 1994)": 0.50,
    "ดินที่มีโครงสร้างไม่มั่นคง (Smoltczyk 1983)": 0.50,
    "ทรายและตะกอนทราย (Smoltczyk 1983)": 0.67,
    "ทรายความละเอียด<15% (Gouw 1989)": 0.80,
    "ทรายปนตะกอนทรายความละเอียด<35% (Gouw 1989)": 0.35,
    "กำหนดเอง / Custom": None,
}

# ตาราง UAE : พลังงานที่ใช้ต่อหน่วยปริมาตร (สไลด์หน้า 17) หน่วย kJ/m3
UAE_TABLE = {
    "มวลรวมหยาบระบายน้ำดี": 225,
    "มวลรวมละเอียดกึ่งระบาย/ดินเหนียว (เหนือระดับน้ำใต้ดิน)": 300,
    "ทรายปนตะกอนทรายอิ่มตัว (มวลละเอียด 15-35%)": 590,
    "บ่อฝังกลบขยะ (Landfill)": 850,
    "กำหนดเอง / Custom": None,
}

# ---------------------------------------------------------------
# ตั้งค่าหน้าเว็บ + ธีมสีน้ำเงินเข้ม (Modern / Formal)
# ---------------------------------------------------------------
st.set_page_config(
    page_title="Dynamic Compaction Design Calculator",
    page_icon="🏗️",
    layout="wide",
)

st.markdown(
    """
    <style>
        :root {
            --navy: #0B1F3A;
            --navy2: #12315C;
            --accent: #2E6BE6;
            --bg: #F4F6FA;
        }
        .stApp { background-color: var(--bg); }
        h1, h2, h3 { color: var(--navy); font-family: 'Segoe UI', sans-serif; }
        section[data-testid="stSidebar"] {
            background-color: var(--navy);
        }
        section[data-testid="stSidebar"] * { color: #FFFFFF !important; }
        div[data-testid="stMetric"] {
            background-color: white;
            border-left: 6px solid var(--accent);
            border-radius: 10px;
            padding: 14px 18px;
            box-shadow: 0 1px 4px rgba(0,0,0,0.08);
        }
        .step-card {
            background-color: white;
            border-radius: 12px;
            padding: 18px 22px;
            margin-bottom: 16px;
            border-top: 4px solid var(--navy2);
            box-shadow: 0 1px 6px rgba(0,0,0,0.08);
        }
        .step-title {
            color: var(--navy2);
            font-weight: 700;
            font-size: 1.05rem;
            margin-bottom: 6px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🏗️ Dynamic Compaction Design Calculator")
st.caption("โปรแกรมคำนวณออกแบบการบดอัดดินด้วยวิธีพลศาสตร์ (Ground Improvement Technique)")

# ---------------------------------------------------------------
# Sidebar : รับ input จากผู้ใช้
# ---------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ ข้อมูลนำเข้า (Input)")

    st.subheader("1) ความลึกที่ต้องการปรับปรุง")
    Di = st.number_input("ความลึก Di (m)", min_value=0.5, value=6.0, step=0.5)

    st.subheader("2) ชนิดดิน (สำหรับหาค่า n)")
    nc_choice = st.selectbox("เลือกประเภทดิน (ตาราง nc)", list(NC_TABLE.keys()), index=1)
    if NC_TABLE[nc_choice] is None:
        nc = st.number_input("ระบุค่า n (0.3 - 1.0)", min_value=0.30, max_value=1.00, value=0.50, step=0.01)
    else:
        nc = NC_TABLE[nc_choice]
        st.info(f"ค่า n ที่ใช้ = **{nc}**")

    st.subheader("3) ชนิดดิน (สำหรับพลังงาน UAE)")
    uae_choice = st.selectbox("เลือกประเภทดิน (ตาราง UAE)", list(UAE_TABLE.keys()), index=0)
    if UAE_TABLE[uae_choice] is None:
        UAE = st.number_input("ระบุค่า UAE (kJ/m³)", min_value=50, value=225, step=5)
    else:
        UAE = UAE_TABLE[uae_choice]
        st.info(f"ค่า UAE ที่ใช้ = **{UAE} kJ/m³**")

    st.subheader("4) ข้อมูลตุ้ม/แป้นกระแทก (Tamper)")
    Wt = st.number_input("น้ำหนักตุ้ม Wt (ton)", min_value=1.0, value=20.0, step=1.0)
    D = st.number_input("เส้นผ่านศูนย์กลางตุ้ม D (m)", min_value=0.5, value=2.0, step=0.1)
    T = st.number_input("ความหนาตุ้ม T (m)", min_value=0.3, value=1.5, step=0.1)

    st.subheader("5) แผนการบดอัด")
    Np = st.number_input("จำนวนรอบการบดอัด (Np)", min_value=1, value=2, step=1)
    pattern = st.radio("รูปแบบผังหลุมกระแทก", ["Square (สี่เหลี่ยม)", "Triangular (สามเหลี่ยม)"])
    s_mult = st.slider("ตัวคูณระยะห่างจุดตก S = k × D", 1.5, 2.5, 2.0, 0.1)

    st.subheader("6) ความสูงยกตุ้ม (ปรับตั้งค่าได้)")
    auto_hd = (Di / nc) ** 2 / Wt if nc > 0 else 0
    st.caption(f"ค่าที่คำนวณได้จากสูตร Di = n√(Wt·Hd)  →  Hd = {auto_hd:.2f} m")
    Hd = st.number_input(
        "ความสูงยกตุ้ม Hd (m) — ปรับให้เป็นค่าที่ใช้งานจริงได้",
        min_value=1.0, value=float(math.ceil(auto_hd)), step=0.5,
    )

# ---------------------------------------------------------------
# การคำนวณตามลำดับ 6 ขั้นตอน
# ---------------------------------------------------------------

# ขั้นที่ 1 : ความลึกจริงที่ทำได้จาก Hd ที่เลือก
Di_actual = nc * math.sqrt(Wt * Hd)

# ขั้นที่ 2 : พลังงานต่อการกระแทก 1 ครั้ง
E_drop = Wt * Hd            # ton-m
E_drop_kNm = E_drop * G      # kN-m (kJ)
energy_ok = 80 <= E_drop <= 800

# ขั้นที่ 3 : พลังงานรวมที่ต้องใช้
AE_total = UAE * Di          # kJ/m2 (ต่อพื้นที่ 1 ตร.ม.)

# ขั้นที่ 4 : พลังงานจากการบดอัดผิว (Ironing pass) - ใช้ d_cd = ความหนาตุ้ม T
d_cd_iron = T
AE_IP = UAE * d_cd_iron

# ขั้นที่ 5 : พลังงานที่ใช้ในการตกกระแทกหนัก (High Energy Pass)
AE_HEP = (AE_total - AE_IP) / Np

# ขั้นที่ 6 : ระยะห่างจุดตกกระแทก และพื้นที่อิทธิพล
S = s_mult * D
if pattern.startswith("Square"):
    Ae = S ** 2
else:
    Ae = 0.867 * S ** 2

# ขั้นที่ 7 : จำนวนครั้งของการตกกระแทกต่อจุด (ต่อ 1 รอบ)
Nd_raw = (AE_HEP * Ae) / (Wt * Hd * G)
Nd = max(1, math.ceil(Nd_raw))
nd_typical_ok = 5 <= Nd <= 10

# ขั้นที่ 8 : ประมาณความลึกหลุมกระแทก (Crater depth)
d_cd_actual = 0.028 * (Nd ** 0.55) * math.sqrt(Wt * Hd)
d_cd_allow = T + 0.3
crater_ok = d_cd_actual <= d_cd_allow

# ---------------------------------------------------------------
# แสดงผลลัพธ์หลัก (Metrics)
# ---------------------------------------------------------------
st.markdown("## 📊 สรุปผลการออกแบบ")
c1, c2, c3, c4 = st.columns(4)
c1.metric("ความสูงยกตุ้ม Hd", f"{Hd:.2f} m")
c2.metric("ความลึกที่ทำได้จริง", f"{Di_actual:.2f} m", f"{Di_actual - Di:+.2f} m เทียบเป้าหมาย")
c3.metric("จำนวนครั้งกระแทก/จุด/รอบ", f"{Nd} ครั้ง")
c4.metric("จำนวนรอบบดอัด", f"{Np} รอบ")

st.divider()

# ---------------------------------------------------------------
# รายละเอียดขั้นตอนการคำนวณ (Step-by-step)
# ---------------------------------------------------------------
st.markdown("## 🧮 ขั้นตอนการคำนวณ")

with st.container():
    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 1: ความสูงยกตุ้ม/แป้นกระแทก (Hd)</div>
        Di = n<sub>c</sub> × √(W<sub>t</sub> × H<sub>d</sub>) &nbsp;→&nbsp;
        ใช้ H<sub>d</sub> = <b>{Hd:.2f} m</b> จะได้ความลึกจริง Di = <b>{Di_actual:.2f} m</b>
        (เป้าหมาย {Di:.2f} m)
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 2: พลังงานต่อการกระแทก 1 ครั้ง (Energy per Drop)</div>
        E = W<sub>t</sub> × H<sub>d</sub> = {Wt:.1f} × {Hd:.2f} = <b>{E_drop:.2f} ton-m</b>
        ( = {E_drop_kNm:,.0f} kN·m )<br>
        เกณฑ์ทั่วไป (Mayne et al. 1984): 80–800 ton-m &nbsp;→&nbsp;
        {"✅ อยู่ในเกณฑ์ใช้งานได้" if energy_ok else "⚠️ อยู่นอกเกณฑ์ทั่วไป ควรพิจารณาปรับ Wt หรือ Hd"}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 3: พลังงานรวมที่ต้องใช้ (Total Applied Energy)</div>
        AE<sub>total</sub> = UAE × D<sub>i</sub> = {UAE} × {Di:.2f} = <b>{AE_total:,.2f} kJ/m²</b>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 4: พลังงานบดอัดผิว (Ironing Pass)</div>
        AE<sub>IP</sub> = UAE × d<sub>cd</sub> = {UAE} × {d_cd_iron:.2f} (≈ความหนาตุ้ม) =
        <b>{AE_IP:,.2f} kJ/m²</b>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 5: พลังงานตกกระแทกหนัก (High Energy Pass)</div>
        AE<sub>HEP</sub> = (AE<sub>total</sub> − AE<sub>IP</sub>) / N<sub>p</sub>
        = ({AE_total:,.2f} − {AE_IP:,.2f}) / {Np} = <b>{AE_HEP:,.2f} kJ/m²</b>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 6: ระยะห่างจุดตก และพื้นที่อิทธิพล</div>
        S = {s_mult:.1f} × D = {s_mult:.1f} × {D:.2f} = <b>{S:.2f} m</b><br>
        A<sub>e</sub> = {"S²" if pattern.startswith("Square") else "0.867 S²"}
        = <b>{Ae:.2f} m²</b> ({pattern})
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 7: จำนวนครั้งของการตกกระแทกต่อจุด (Number of Drops)</div>
        N<sub>d</sub> = (AE<sub>HEP</sub> × A<sub>e</sub>) / (W<sub>t</sub> × H<sub>d</sub> × g)
        = ({AE_HEP:,.2f} × {Ae:.2f}) / ({Wt:.1f} × {Hd:.2f} × 9.81)
        = {Nd_raw:.2f} → ปัดขึ้นเป็น <b>{Nd} ครั้ง/จุด/รอบ</b><br>
        โดยทั่วไปมักอยู่ในช่วง 5–10 ครั้ง &nbsp;→&nbsp;
        {"✅ อยู่ในช่วงปกติ" if nd_typical_ok else "⚠️ นอกช่วงทั่วไป ควรพิจารณาปรับพารามิเตอร์"}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="step-card">
        <div class="step-title">ขั้นที่ 8: ตรวจสอบความลึกหลุมกระแทก (Crater Depth Check)</div>
        d<sub>cd</sub> = 0.028 × N<sub>d</sub><sup>0.55</sup> × √(W<sub>t</sub> × H<sub>d</sub>)
        = <b>{d_cd_actual:.2f} m</b><br>
        ค่าที่ยอมให้ = ความหนาตุ้ม + 0.3 = {T:.2f} + 0.3 = <b>{d_cd_allow:.2f} m</b> &nbsp;→&nbsp;
        {"✅ อยู่ในเกณฑ์ที่ยอมรับได้" if crater_ok else "⚠️ ความลึกหลุมเกินค่าที่ยอมรับ ควรเพิ่มจำนวนรอบหรือปรับ Nd"}
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()

# ---------------------------------------------------------------
# กราฟ
# ---------------------------------------------------------------
st.markdown("## 📈 กราฟประกอบการออกแบบ")

g1, g2 = st.columns(2)

# กราฟ 1: พลังงานต่อการกระแทก เทียบเกณฑ์ทั่วไป
with g1:
    fig1 = go.Figure()
    fig1.add_trace(go.Bar(
        x=["พลังงานต่อการกระแทก (ค่าที่ออกแบบ)"],
        y=[E_drop],
        marker_color="#2E6BE6",
        text=[f"{E_drop:.1f} ton-m"],
        textposition="outside",
        name="ค่าที่ออกแบบ",
    ))
    fig1.add_hrect(y0=80, y1=800, fillcolor="#12315C", opacity=0.15,
                    annotation_text="ช่วงทั่วไป 80–800 ton-m", annotation_position="top left")
    fig1.update_layout(
        title="Energy per Drop เทียบเกณฑ์ทั่วไป",
        yaxis_title="ton-m",
        plot_bgcolor="white",
        font=dict(color="#0B1F3A"),
        height=400,
    )
    st.plotly_chart(fig1, use_container_width=True)

# กราฟ 2: ความลึกหลุมกระแทก เทียบค่าที่ยอมให้
with g2:
    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=["ความลึกหลุม (คำนวณได้)", "ค่าที่ยอมให้"],
        y=[d_cd_actual, d_cd_allow],
        marker_color=["#2E6BE6", "#94A3B8"],
        text=[f"{d_cd_actual:.2f} m", f"{d_cd_allow:.2f} m"],
        textposition="outside",
    ))
    fig2.update_layout(
        title="Crater Depth: คำนวณได้ vs ค่าที่ยอมให้",
        yaxis_title="เมตร",
        plot_bgcolor="white",
        font=dict(color="#0B1F3A"),
        height=400,
    )
    st.plotly_chart(fig2, use_container_width=True)

# กราฟ 3: ผังจุดตกกระแทก (Drop pattern)
st.markdown("### 🗺️ ผังจุดตกกระแทก (Drop Pattern Layout)")
n_rows, n_cols = 5, 5
xs, ys = [], []
if pattern.startswith("Square"):
    for i in range(n_rows):
        for j in range(n_cols):
            xs.append(j * S)
            ys.append(i * S)
else:  # triangular / staggered
    for i in range(n_rows):
        offset = (S / 2) if i % 2 == 1 else 0
        for j in range(n_cols):
            xs.append(j * S + offset)
            ys.append(i * (S * 0.867))

fig3 = go.Figure()
fig3.add_trace(go.Scatter(
    x=xs, y=ys, mode="markers",
    marker=dict(size=D * 12, color="#12315C", opacity=0.55, line=dict(width=2, color="#2E6BE6")),
    name="จุดตกกระแทก",
))
fig3.update_layout(
    title=f"ผังจุดตกกระแทก (S = {S:.2f} m, D = {D:.2f} m) — {pattern}",
    xaxis_title="เมตร", yaxis_title="เมตร",
    plot_bgcolor="white", font=dict(color="#0B1F3A"),
    yaxis=dict(scaleanchor="x", scaleratio=1),
    height=500,
)
st.plotly_chart(fig3, use_container_width=True)

# ---------------------------------------------------------------
# ตารางสรุปผล + ปุ่มดาวน์โหลด
# ---------------------------------------------------------------
st.markdown("## 📋 ตารางสรุปผลการคำนวณ")

summary = pd.DataFrame({
    "รายการ": [
        "ความลึกเป้าหมาย (Di)", "ความลึกที่ทำได้จริง", "ค่า n ที่ใช้", "ค่า UAE ที่ใช้",
        "น้ำหนักตุ้ม (Wt)", "ความสูงยกตุ้ม (Hd)", "พลังงานต่อการกระแทก (E)",
        "พลังงานรวมที่ต้องใช้ (AE_total)", "พลังงานบดอัดผิว (AE_IP)",
        "พลังงานตกกระแทกหนัก (AE_HEP)", "ระยะห่างจุดตก (S)", "พื้นที่อิทธิพล (Ae)",
        "จำนวนครั้งกระแทก/จุด/รอบ (Nd)", "จำนวนรอบบดอัด (Np)",
        "ความลึกหลุมกระแทก (คำนวณ)", "ความลึกหลุมกระแทก (ยอมให้)",
    ],
    "ค่า": [
        f"{Di:.2f} m", f"{Di_actual:.2f} m", f"{nc:.2f}", f"{UAE} kJ/m³",
        f"{Wt:.1f} ton", f"{Hd:.2f} m", f"{E_drop:.2f} ton-m",
        f"{AE_total:,.2f} kJ/m²", f"{AE_IP:,.2f} kJ/m²",
        f"{AE_HEP:,.2f} kJ/m²", f"{S:.2f} m", f"{Ae:.2f} m²",
        f"{Nd} ครั้ง", f"{Np} รอบ",
        f"{d_cd_actual:.2f} m", f"{d_cd_allow:.2f} m",
    ],
})
st.dataframe(summary, use_container_width=True, hide_index=True)

csv = summary.to_csv(index=False).encode("utf-8-sig")
st.download_button("⬇️ ดาวน์โหลดผลสรุป (CSV)", csv, "dynamic_compaction_summary.csv", "text/csv")

st.markdown("---")
st.caption("อ้างอิงสูตรจากเอกสารประกอบการสอน วิชา 020323304 Ground Improvement Technique — Asst. Dr. Ittipon Meepon, KMUTNB")
