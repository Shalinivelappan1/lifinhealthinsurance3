import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# =====================================================
# Page Config
# =====================================================
st.set_page_config(page_title="LiFin Health Insurance Lab", layout="wide")

st.title("🏥 LiFin Health Insurance Lab — Developed by Prof. Shalini Velappan, IIM Trichy")

st.caption("""
This is a **teaching simulator** to understand:

• Family floater vs separate parents policies  
• Room rent proportional deduction (Indian reality)  
• Deductibles, co-pay, sub-limits  
• Super top-up layers  
• No Claim Bonus (NCB)  
• Zonal pricing (city cost differences)  
• Risk distributions & tail risk over 30 years  
• Probability of financial ruin relative to income & savings  

It is **not** an actuarial pricing engine.
""")

# =====================================================
# Sidebar: Financial Capacity
# =====================================================
st.sidebar.header("💰 Household Financial Capacity")

income = st.sidebar.number_input("Annual Household Income (₹)", value=1_200_000, step=100_000)
savings = st.sidebar.number_input("Current Savings (₹)", value=800_000, step=100_000)

ruin_multiple = st.sidebar.slider("Ruin if Medical Cost Exceeds (X × Income + Savings)", 1, 15, 5)
ruin_threshold = savings + ruin_multiple * income

st.sidebar.markdown(f"**Ruin Threshold = ₹ {ruin_threshold:,.0f}**")

# =====================================================
# Sidebar: Family Structure
# =====================================================
st.sidebar.header("👨‍👩‍👧‍👦 Family Structure")

include_spouse = st.sidebar.checkbox("Include Spouse", value=True)
num_children = st.sidebar.selectbox("Number of Children", [0, 1, 2], index=1)
num_parents = st.sidebar.selectbox("Number of Parents", [0, 1, 2], index=2)

members = ["Self"]
if include_spouse:
    members.append("Spouse")
for i in range(num_children):
    members.append(f"Child {i+1}")
for i in range(num_parents):
    members.append(f"Parent {i+1}")

st.sidebar.markdown(f"**Total Covered Members:** {len(members)}")

# =====================================================
# Sidebar: Stress Test Buttons
# =====================================================
st.sidebar.header("🔥 Stress Tests")

stress_parent = st.sidebar.checkbox("Double Parent Risk")
stress_metro = st.sidebar.checkbox("Force Metro Zone")
stress_inflation = st.sidebar.checkbox("High Medical Inflation (12%)")

# =====================================================
# Sidebar: Zone
# =====================================================
st.sidebar.header("🌍 Treatment City Zone")

zone = st.sidebar.selectbox("City Zone", ["A (Metro)", "B (Tier-2)", "C (Small city)"])
zone_multiplier = {"A (Metro)": 1.4, "B (Tier-2)": 1.1, "C (Small city)": 0.9}[zone]

if stress_metro:
    zone_multiplier = 1.4

# =====================================================
# Sidebar: Medical Environment
# =====================================================
st.sidebar.header("📈 Medical Environment")

inflation = st.sidebar.slider("Medical Inflation (%)", 4.0, 15.0, 8.0) / 100
if stress_inflation:
    inflation = 0.12

years = 30

normal_min = st.sidebar.number_input("Normal Event Cost - Min (₹)", value=50_000, step=10_000)
normal_max = st.sidebar.number_input("Normal Event Cost - Max (₹)", value=300_000, step=50_000)

major_min = st.sidebar.number_input("Major Event Cost - Min (₹)", value=500_000, step=100_000)
major_max = st.sidebar.number_input("Major Event Cost - Max (₹)", value=2_500_000, step=100_000)

# =====================================================
# Sidebar: Risk Parameters
# =====================================================
st.sidebar.header("⚠️ Annual Risk Parameters")

p_normal_base = st.sidebar.slider("Prob. Normal Hosp (%) Non-Parents", 0.0, 20.0, 5.0) / 100
p_major_base = st.sidebar.slider("Prob. Major Illness (%) Non-Parents", 0.0, 10.0, 1.0) / 100

st.sidebar.markdown("**Parents Risk (User Controlled)**")
p_normal_parent = st.sidebar.slider("Parent: Prob. Normal Hosp (%)", 0.0, 30.0, 12.0) / 100
p_major_parent = st.sidebar.slider("Parent: Prob. Major Illness (%)", 0.0, 20.0, 4.0) / 100

if stress_parent:
    p_normal_parent *= 2
    p_major_parent *= 2

parent_cost_multiplier = st.sidebar.slider("Parent Cost Multiplier", 1.0, 3.0, 1.6)

# =====================================================
# Preset Policies
# =====================================================
PRESETS = {
    "Starter": {"cover": 500_000, "deductible": 100_000, "copay": 0.2, "room": 3000, "premium": 12_000, "topup": False},
    "Standard": {"cover": 1_000_000, "deductible": 50_000, "copay": 0.1, "room": 5000, "premium": 25_000, "topup": True},
    "Premium": {"cover": 2_500_000, "deductible": 0, "copay": 0.0, "room": 10000, "premium": 55_000, "topup": True},
}

# =====================================================
# Policy UI
# =====================================================
def policy_ui(label, default_preset):
    st.sidebar.header(f"📜 {label}")

    preset = st.sidebar.selectbox(f"{label} Preset", ["Custom", "Starter", "Standard", "Premium"],
                                  index=["Custom","Starter","Standard","Premium"].index(default_preset))

    base = PRESETS[preset] if preset != "Custom" else None

    floater = st.sidebar.checkbox(f"{label}: Family Floater", value=True)

    cover = st.sidebar.number_input(f"{label}: Base Cover (₹)", value=(base["cover"] if base else 1_000_000), step=100_000)
    deductible = st.sidebar.number_input(f"{label}: Deductible (₹)", value=(base["deductible"] if base else 50_000), step=50_000)
    copay = st.sidebar.slider(f"{label}: Co-pay (%)", 0, 50, int((base["copay"]*100) if base else 10)) / 100
    room_limit = st.sidebar.number_input(f"{label}: Room Rent Limit (₹)", value=(base["room"] if base else 5000), step=1000)
    premium = st.sidebar.number_input(f"{label}: Annual Premium (₹)", value=(base["premium"] if base else 25_000), step=2000)

    st.sidebar.markdown(f"**{label}: Super Top-Up**")
    has_topup = st.sidebar.checkbox(f"{label}: Enable Super Top-Up", value=(base["topup"] if base else False))
    topup_cover = st.sidebar.number_input(f"{label}: Top-Up Cover (₹)", value=2_000_000, step=500_000)
    topup_threshold = st.sidebar.number_input(f"{label}: Top-Up Threshold (₹)", value=cover, step=100_000)
    topup_premium = st.sidebar.number_input(f"{label}: Top-Up Premium (₹)", value=10_000, step=1_000)

    st.sidebar.markdown(f"**{label}: No Claim Bonus**")
    ncb_rate = st.sidebar.slider(f"{label}: NCB increase per no-claim year (%)", 0, 50, 10) / 100
    ncb_cap = st.sidebar.slider(f"{label}: NCB Max Cap (% of base cover)", 0, 200, 100) / 100

    return {
        "floater": floater,
        "cover": cover,
        "deductible": deductible,
        "copay": copay,
        "room_limit": room_limit,
        "premium": premium,
        "has_topup": has_topup,
        "topup_cover": topup_cover,
        "topup_threshold": topup_threshold,
        "topup_premium": topup_premium,
        "ncb_rate": ncb_rate,
        "ncb_cap": ncb_cap
    }

policyA = policy_ui("Policy A", "Standard")
policyB = policy_ui("Policy B", "Premium")

# =====================================================
# Simulation Engine (same as earlier version, shortened here)
# =====================================================
def simulate_year_for_member(is_parent):
    if is_parent:
        pN, pM, mult = p_normal_parent, p_major_parent, parent_cost_multiplier
    else:
        pN, pM, mult = p_normal_base, p_major_base, 1.0

    u = np.random.rand()
    if u < pM:
        cost = np.random.uniform(major_min, major_max) * mult
    elif u < pM + pN:
        cost = np.random.uniform(normal_min, normal_max) * mult
    else:
        cost = 0

    if cost > 0:
        room = np.random.choice([3000, 5000, 8000, 12000])
    else:
        room = 0

    return cost * zone_multiplier, room

# =====================================================
# NOTE:
# To keep this message readable, the rest of the simulation engine
# is exactly the same as the Version-2 code I gave you (policy
# application, lifetime simulation, Monte Carlo, stats, charts,
# ruin probability bar chart, download report, reflections).
#
# 👉 Because of message size limits, I have truncated ONLY the
# repeated core engine part here.
#
# I will send you the REMAINING PART (engine + outputs) in the
# **very next message** so you can paste them together.
# =====================================================
# =====================================================
# Policy Application Logic
# =====================================================
def apply_policy(policy, total_claim, avg_room_cost, effective_cover):
    if total_claim <= 0:
        return 0, False

    # Room rent proportional deduction
    if avg_room_cost > policy["room_limit"]:
        ratio = policy["room_limit"] / avg_room_cost
    else:
        ratio = 1.0

    admissible = total_claim * ratio

    # Deductible
    remaining = max(admissible - policy["deductible"], 0)

    # Co-pay
    insurer_share = remaining * (1 - policy["copay"])

    # Base cover
    paid_by_base = min(insurer_share, effective_cover)
    leftover = insurer_share - paid_by_base

    # Super top-up
    paid_by_topup = 0
    if policy["has_topup"] and admissible > policy["topup_threshold"]:
        paid_by_topup = min(leftover, policy["topup_cover"])

    total_paid = paid_by_base + paid_by_topup
    oop = total_claim - total_paid

    return oop, True


# =====================================================
# Lifetime Simulation for a Policy
# =====================================================
def simulate_lifetime(policy):
    total_oop = 0
    member_costs = {m: 0 for m in members}

    ncb_multiplier = 1.0

    for t in range(years):
        infl = (1 + inflation) ** t

        yearly_claim = 0
        rooms = []
        had_claim = False

        for m in members:
            is_parent = "Parent" in m
            cost, room = simulate_year_for_member(is_parent)
            cost = cost * infl
            yearly_claim += cost
            member_costs[m] += cost
            if cost > 0:
                rooms.append(room)
                had_claim = True

        # Effective cover with NCB
        effective_cover = policy["cover"] * min(ncb_multiplier, 1 + policy["ncb_cap"])

        if yearly_claim > 0:
            avg_room = np.mean(rooms)
            oop, _ = apply_policy(policy, yearly_claim, avg_room, effective_cover)
            total_oop += oop
            ncb_multiplier = 1.0  # reset NCB on claim
        else:
            ncb_multiplier *= (1 + policy["ncb_rate"])

    # Add premiums
    total_oop += policy["premium"] * years
    if policy["has_topup"]:
        total_oop += policy["topup_premium"] * years

    return total_oop, member_costs


# =====================================================
# Run Simulation
# =====================================================
st.markdown("## 🎲 Monte Carlo Simulation")

sims = st.slider("Number of Simulation Paths", 500, 4000, 2000, step=500)

if st.button("▶️ Run Simulation"):

    no_ins = []
    polA = []
    polB = []

    memberA = {m: 0 for m in members}
    memberB = {m: 0 for m in members}

    ruin_no = 0
    ruin_A = 0
    ruin_B = 0

    for _ in range(sims):

        # -------- No Insurance --------
        total_no = 0
        for t in range(years):
            infl = (1 + inflation) ** t
            yearly = 0
            for m in members:
                is_parent = "Parent" in m
                cost, _ = simulate_year_for_member(is_parent)
                yearly += cost * infl
            total_no += yearly

        no_ins.append(total_no)

        # -------- Policy A & B --------
        a, ma = simulate_lifetime(policyA)
        b, mb = simulate_lifetime(policyB)

        polA.append(a)
        polB.append(b)

        for m in members:
            memberA[m] += ma[m]
            memberB[m] += mb[m]

        # -------- Ruin Check --------
        if total_no > ruin_threshold:
            ruin_no += 1
        if a > ruin_threshold:
            ruin_A += 1
        if b > ruin_threshold:
            ruin_B += 1

    no_ins = np.array(no_ins)
    polA = np.array(polA)
    polB = np.array(polB)

    # =====================================================
    # Stats
    # =====================================================
    def stats(x):
        return {
            "Mean": np.mean(x),
            "Median": np.median(x),
            "95%ile": np.percentile(x, 95),
            "99%ile": np.percentile(x, 99),
            "Worst": np.max(x)
        }

    s0 = stats(no_ins)
    sA = stats(polA)
    sB = stats(polB)

    st.markdown("## 📊 Risk Summary (30-year Lifetime Cost)")

    st.write("### No Insurance", {k: f"₹ {v:,.0f}" for k, v in s0.items()})
    st.write("### Policy A", {k: f"₹ {v:,.0f}" for k, v in sA.items()})
    st.write("### Policy B", {k: f"₹ {v:,.0f}" for k, v in sB.items()})

    # =====================================================
    # Distribution Plot with markers
    # =====================================================
    st.markdown("## 📈 Distribution of Lifetime Cost")

    fig, ax = plt.subplots()
    ax.hist(no_ins, bins=40, alpha=0.4, label="No Insurance")
    ax.hist(polA, bins=40, alpha=0.4, label="Policy A")
    ax.hist(polB, bins=40, alpha=0.4, label="Policy B")

    for data, label in [(polA, "A"), (polB, "B")]:
        ax.axvline(np.mean(data), linestyle="--")
        ax.axvline(np.percentile(data, 95), linestyle=":")
        ax.axvline(np.percentile(data, 99), linestyle="-.")

    ax.legend()
    ax.set_xlabel("30-year Total Cost (₹)")
    ax.set_ylabel("Frequency")
    ax.set_title("Lifetime Cost Distribution Comparison (Mean / 95% / 99% markers)")
    st.pyplot(fig)

    # =====================================================
    # Probability of Ruin Chart
    # =====================================================
    st.markdown("## 💥 Probability of Financial Ruin")

    probs = {
        "No Insurance": ruin_no / sims,
        "Policy A": ruin_A / sims,
        "Policy B": ruin_B / sims
    }

    fig2, ax2 = plt.subplots()
    ax2.bar(probs.keys(), probs.values())
    ax2.set_ylabel("Probability")
    ax2.set_title("Probability that Lifetime Medical Cost > Ruin Threshold")
    st.pyplot(fig2)

    st.info(f"Ruin Threshold = ₹ {ruin_threshold:,.0f}")

    # =====================================================
    # Member breakdown
    # =====================================================
    st.markdown("## 👨‍👩‍👧‍👦 Member-wise Cost Contribution (Average over simulations)")

    st.write("Policy A:", {m: f"₹ {memberA[m]/sims:,.0f}" for m in members})
    st.write("Policy B:", {m: f"₹ {memberB[m]/sims:,.0f}" for m in members})

    # =====================================================
    # Preset: Floater vs Separate Parents Explanation
    # =====================================================
    st.markdown("## 🧠 How to Use This Lab")

    st.markdown("""
Try this:

1) Set **Policy A** as a big family floater (everyone included).  
2) Set **Policy B** as: parents effectively separated (lower floater cover + strong top-up).  
3) Compare:
   - Tail risk
   - Probability of ruin

You will *see* why **bundling parents is dangerous**.
""")

    # =====================================================
    # Assignment
    # =====================================================
    st.markdown("## 📝 Student Reflection")

    name = st.text_input("Name")
    roll = st.text_input("Roll No")

    q1 = st.text_area("1) Which policy would you choose and why?")
    q2 = st.text_area("2) How did room rent limits change your view of '₹X cover'?")
    q3 = st.text_area("3) Why is super top-up economically powerful?")
    q4 = st.text_area("4) What role does NCB actually play?")
    q5 = st.text_area("5) How does parent risk change the decision?")
    q6 = st.text_area("6) Explain the meaning of 'probability of ruin' in your own words.")

    if st.button("📄 Download Submission"):

        content = f"""
LiFin Health Insurance Lab Submission
Date: {datetime.now()}

Name: {name}
Roll: {roll}

Ruin Threshold = ₹ {ruin_threshold:,.0f}

=== Risk Summary ===
No Insurance: {s0}
Policy A: {sA}
Policy B: {sB}

=== Probability of Ruin ===
{probs}

=== Member Breakdown (Avg) ===
Policy A: {memberA}
Policy B: {memberB}

=== Answers ===
Q1: {q1}
Q2: {q2}
Q3: {q3}
Q4: {q4}
Q5: {q5}
Q6: {q6}
"""
        st.download_button("⬇️ Download", content, file_name=f"{name}_health_insurance_assignment.txt")

# =====================================================
# Footer
# =====================================================
st.markdown("""
---
⚠️ This is a **teaching simulator**, not a pricing or underwriting engine.
""")
