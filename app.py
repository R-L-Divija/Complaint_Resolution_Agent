
import html
import json
import os
import streamlit as st
import pandas as pd
from langchain_core.messages import HumanMessage

from workflow import complaint_workflow
from tools.lookup_tools import (
    get_customer_details,
    get_product_details
)
from tools.save_case import save_resolution_case


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Aurelia Atelier | Customer Care",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

def render_html(markup: str) -> None:
    """Render HTML via st.markdown without triggering Markdown code blocks."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


render_html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background-color: #F8F5EF;
    color: #332E26;
}

header[data-testid="stHeader"] {
    background-color: #F8F5EF;
    border-bottom: 1px solid #EAE2D4;
}

header[data-testid="stHeader"] * {
    color: #332E26;
}

/* Main content */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

h1, h2, h3 {
    font-family: 'Playfair Display', serif;
    color: #332E26;
}

p, li, span, div[data-testid="stCaptionContainer"] {
    color: #332E26;
}

div[data-testid="stCaptionContainer"] p {
    color: #756B5C !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #211F1A;
    border-right: 1px solid #3A3329;
}

section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] svg {
    color: #F4EBDD;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 7px;
    transition: all 0.2s ease;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: #363128;
    border: 1px solid #B99A62;
    transform: translateX(4px);
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background: #4C4231;
    border: 1px solid #C5A46D;
}

/* Buttons */
.stButton > button,
div[data-testid="stFormSubmitButton"] > button {
    background-color: #A88B58;
    color: #FFFFFF !important;
    border: 1px solid #A88B58;
    border-radius: 8px;
    padding: 10px 18px;
    font-weight: 600;
    transition: background-color 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
    box-shadow: 0 2px 6px rgba(51, 46, 38, 0.08);
}

.stButton > button p,
.stButton > button span,
div[data-testid="stFormSubmitButton"] > button p,
div[data-testid="stFormSubmitButton"] > button span {
    color: #FFFFFF !important;
}

.stButton > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    background-color: #8E7448;
    border-color: #8E7448;
    color: #FFFFFF !important;
    box-shadow: 0 4px 10px rgba(51, 46, 38, 0.14);
}

.stButton > button:focus,
div[data-testid="stFormSubmitButton"] > button:focus {
    outline: none;
    box-shadow: 0 0 0 3px rgba(197, 164, 109, 0.35);
}

/* Forms & Inputs */
div[data-testid="stForm"] {
    background-color: #FFFEFC;
    border: 1px solid #E5DED2;
    border-radius: 12px;
    padding: 24px;
    box-shadow: 0 2px 10px rgba(51, 46, 38, 0.04);
}

label[data-testid="stWidgetLabel"] p {
    color: #332E26 !important;
    font-weight: 600;
}

.stTextInput input,
.stTextArea textarea {
    background-color: #FFFEFC !important;
    border: 1px solid #D9D0C1 !important;
    border-radius: 8px !important;
    color: #332E26 !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #9A8F7D !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    color: #6D6252;
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    color: #A88B58 !important;
}

/* Expanders & Containers */
div[data-testid="stExpander"] {
    background-color: #FFFEFC;
    border: 1px solid #E5DED2;
    border-radius: 10px;
}

div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary p {
    color: #332E26 !important;
    font-weight: 600;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFEFC;
    border-color: #E5DED2 !important;
    border-radius: 10px;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background: #FFFEFC;
    border: 1px solid #E5DED2;
    padding: 16px;
    border-radius: 10px;
}

/* Divider */
hr {
    border-color: #DED4C3;
}

/* Footer */
footer {
    visibility: hidden;
}
</style>
""")


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "analysis_completed": False,
    "thread_id": None,
    "order_id": "",
    "complaint_id": "",
    "workflow_result": {},
    "customer_result": {},
    "product_result": {},
    "chat_history": [],
    "page_navigation": "Dashboard",
    "input_order_id": "",
    "input_complaint_id": "",
    "input_customer_message": "",
    "save_result": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def open_complaint_page():
    st.session_state["page_navigation"] = "Complaint Analysis"


def use_demo_details():
    st.session_state["input_order_id"] = "ORD00001"
    st.session_state["input_complaint_id"] = "CMP00001"
    st.session_state["input_customer_message"] = (
        "My ring arrived damaged. Can I get a replacement?"
    )

    st.session_state["analysis_completed"] = False
    st.session_state["workflow_result"] = {}
    st.session_state["customer_result"] = {}
    st.session_state["product_result"] = {}
    st.session_state["chat_history"] = []
    st.session_state["thread_id"] = None
    st.session_state["save_result"] = None

    st.session_state["page_navigation"] = "Complaint Analysis"


def show_section(title, subtitle=None):
    safe_title = html.escape(str(title))
    render_html(
        f"""
        <div style="font-family:'Playfair Display',serif;font-size:29px;font-weight:600;color:#332E26;">
            {safe_title}
        </div>
        """
    )

    if subtitle:
        safe_subtitle = html.escape(str(subtitle))
        render_html(
            f"<div style='color:#756B5C;font-size:14px;margin-top:5px;'>{safe_subtitle}</div>"
        )

    st.markdown("")


def show_card(title, value, description=""):
    safe_title = html.escape(str(title))
    safe_value = html.escape(str(value))
    safe_desc = html.escape(str(description))
    render_html(
        f"""
        <div style="background:#FFFEFC;border:1px solid #E5DED2;border-radius:10px;padding:18px;min-height:132px;box-shadow:0 2px 8px rgba(51,46,38,0.04);">
            <div style="color:#968366;font-size:12px;font-weight:600;letter-spacing:1px;text-transform:uppercase;">
                {safe_title}
            </div>
            <div style="color:#332E26;font-size:23px;font-weight:600;margin-top:10px;">
                {safe_value}
            </div>
            <div style="color:#756B5C;font-size:12px;margin-top:6px;line-height:1.45;">
                {safe_desc}
            </div>
        </div>
        """
    )


def display_status(status):
    status_text = html.escape(str(status or "Not available").replace("_", " ").title())

    render_html(
        f"""
        <div style="display:inline-block;background:#F0E8D9;color:#80663C;border:1px solid #D9C49B;padding:6px 13px;border-radius:20px;font-size:12px;font-weight:600;">
            {status_text}
        </div>
        """
    )


def get_value(data, *keys, default="Not available"):
    """Get the first available key from a dictionary."""
    if not isinstance(data, dict):
        return default

    for key in keys:
        if key in data and data[key] is not None:
            return data[key]

    return default


def get_result_data(result):
    """Extract the data section from lookup results."""
    if isinstance(result, dict):
        return result.get("data", result)
    return {}


def show_json_details(title, data):
    with st.expander(title):
        st.json(data if data is not None else {})


def show_options(comparison_result):
    options = comparison_result.get("options_compared", [])

    if not options:
        st.info("No resolution options are available.")
        return

    for option in options:
        with st.container(border=True):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown(f"**{option.get('option', 'Option')}**")
                st.write(option.get("reason", "No explanation available."))

                condition = option.get("policy_condition")
                if condition:
                    st.caption(f"Policy condition: {condition}")

            with col2:
                display_status(option.get("status"))

                approval = option.get("approval_given", False)
                st.caption(
                    "Approval given: Yes" if approval
                    else "Approval given: No"
                )


def get_workflow_value(result, *keys, default=None):
    for key in keys:
        if key in result and result[key] is not None:
            return result[key]
    return default


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    render_html("""
    <div style="text-align:center;padding:18px 5px 24px;">
        <div style="font-size:38px;color:#C5A46D;line-height:1;">
            ✦
        </div>
        <div style="font-family:'Playfair Display',serif;font-size:27px;font-weight:600;letter-spacing:2px;color:#E8D4AE;margin-top:8px;">
            AURELIA
        </div>
        <div style="font-size:11px;letter-spacing:4px;color:#E8D4AE;margin-top:2px;">
            ATELIER
        </div>
        <div style="font-size:10px;letter-spacing:1.5px;color:#BEB5A5;margin-top:12px;">
            CUSTOMER CARE STUDIO
        </div>
    </div>
    <hr style="border:none;border-top:1px solid #514633;margin:8px 0 18px;">
    <div style="font-size:11px;font-weight:600;letter-spacing:2px;color:#D9C49B;margin-bottom:10px;">
        MAIN MENU
    </div>
    """)

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Complaint Analysis",
            "Customer Care Chat",
            "Saved Advisory"
        ],
        key="page_navigation",
        label_visibility="collapsed"
    )

    render_html("""
    <div style="background:#292720;border:1px solid #514633;border-radius:10px;padding:16px;margin-top:26px;">
        <div style="font-size:11px;font-weight:600;letter-spacing:1px;color:#D9C49B;">
            PROJECT
        </div>
        <div style="font-size:14px;margin:5px 0 14px;color:#F4EBDD;line-height:1.4;">
            Complaint Resolution Advisory Agent
        </div>
        <div style="font-size:11px;font-weight:600;letter-spacing:1px;color:#D9C49B;">
            POLICY OWNER
        </div>
        <div style="font-size:14px;margin-top:5px;color:#F4EBDD;">
            Aurelia Atelier
        </div>
        <div style="font-size:11px;color:#C2B8A7;margin-top:12px;">
            Synthetic Academic Case Study
        </div>
    </div>
    <div style="text-align:center;color:#A99B83;font-size:10px;letter-spacing:0.8px;margin-top:22px;line-height:1.5;">
        NASSCOM PROJECT DEMONSTRATION<br>
        VERSION 1.0
    </div>
    """)


# --------------------------------------------------
# DASHBOARD PAGE
# --------------------------------------------------

if page == "Dashboard":

    render_html("""
    <div style="color:#A88B58;font-size:12px;font-weight:600;letter-spacing:3px;margin-bottom:10px;">
        NASSCOM PROJECT DEMONSTRATION
    </div>
    <div style="font-family:'Playfair Display',serif;font-size:42px;color:#332E26;font-weight:600;line-height:1.15;">
        Aurelia Atelier
    </div>
    <div style="font-size:15px;color:#756B5C;letter-spacing:0.6px;margin-top:6px;">
        Jewellery Customer Care | Complaint Advisory System
    </div>
    <div style="font-size:11px;color:#9A8F7D;letter-spacing:1px;margin-top:8px;">
        VERSION 1.0
    </div>
    <hr style="border:none;border-top:1px solid #D9C49B;margin:22px 0;">
    <div style="font-family:'Playfair Display',serif;font-size:29px;font-weight:600;color:#332E26;">
        Welcome to Customer Care
    </div>
    <div style="font-size:15px;color:#756B5C;margin-top:6px;">
        A central workspace for complaint assessment and resolution guidance.
    </div>
    """)

    render_html("""
    <div style="background:#F1EADF;border:1px solid #E3D8C5;border-left:4px solid #C5A46D;border-radius:10px;padding:22px 24px;margin:20px 0 24px;box-shadow:0 2px 8px rgba(51,46,38,0.03);">
        <div style="font-family:'Playfair Display',serif;font-size:21px;color:#3A3329;font-weight:600;">
            Advisory Assistant
        </div>
        <div style="font-size:14px;line-height:1.75;color:#574F43;margin-top:10px;">
            Retrieve complaint information, evaluate policy conditions, compare possible resolutions and prepare customer-friendly responses.<br><br>
            <strong style="color:#3A3329;">Final decisions remain with authorised managers.</strong>
        </div>
    </div>
    """)

    st.markdown("### Workspace")

    col1, col2 = st.columns(2)

    with col1:
        st.button(
            "Open Complaint Analysis",
            use_container_width=True,
            on_click=open_complaint_page
        )

    with col2:
        st.button(
            "✦ Use Demo Details",
            use_container_width=True,
            on_click=use_demo_details
        )

    st.markdown("---")

    st.markdown("### How the system works")

    step1, step2, step3, step4 = st.columns(4)

    with step1:
        show_card(
            "STEP 01",
            "Retrieve",
            "Find order and complaint information."
        )

    with step2:
        show_card(
            "STEP 02",
            "Evaluate",
            "Check the applicable policy conditions."
        )

    with step3:
        show_card(
            "STEP 03",
            "Compare",
            "Review possible resolution options."
        )

    with step4:
        show_card(
            "STEP 04",
            "Advise",
            "Prepare guidance for customer care."
        )

    st.markdown("---")

    st.caption(
        "This is a synthetic academic prototype. "
        "It does not represent the actual policies of any real jewellery brand."
    )


# --------------------------------------------------
# COMPLAINT ANALYSIS PAGE
# --------------------------------------------------

elif page == "Complaint Analysis":

    show_section(
        "Complaint Analysis",
        "Retrieve complaint details and generate a policy-based advisory."
    )

    st.button(
        "✦ Use Demo Details",
        use_container_width=True,
        on_click=use_demo_details,
        key="demo_details_button"
    )

    with st.form("complaint_form"):

        st.markdown("### Complaint Information")

        col1, col2 = st.columns(2)

        with col1:
            order_id = st.text_input(
                "Order ID",
                key="input_order_id",
                placeholder="Example: ORD00001"
            )

        with col2:
            complaint_id = st.text_input(
                "Complaint ID",
                key="input_complaint_id",
                placeholder="Example: CMP00001"
            )

        initial_message = st.text_area(
            "Customer Complaint",
            key="input_customer_message",
            placeholder="Describe the customer's complaint...",
            height=120
        )

        submitted = st.form_submit_button(
            "Analyse Complaint",
            use_container_width=True
        )

    if submitted:

        if not order_id.strip() or not complaint_id.strip():
            st.error("Please enter both Order ID and Complaint ID.")

        elif not initial_message.strip():
            st.error("Please enter the customer's complaint.")

        else:

            with st.spinner(
                "Retrieving information and evaluating complaint..."
            ):

                try:

                    import uuid

                    new_thread_id = str(uuid.uuid4())

                    initial_state = {
                        "order_id": order_id.strip(),
                        "complaint_id": complaint_id.strip(),
                        "user_message": initial_message.strip(),
                        "messages": [
                            HumanMessage(content=initial_message.strip())
                        ]
                    }

                    config = {
                        "configurable": {
                            "thread_id": new_thread_id
                        }
                    }

                    result = complaint_workflow.invoke(
                        initial_state,
                        config=config
                    )

                    customer_result = get_customer_details(
                        get_value(
                            get_result_data(
                                get_workflow_value(
                                    result,
                                    "order_result",
                                    "order_details",
                                    default={}
                                )
                            ),
                            "customer_id",
                            default=""
                        )
                    )

                    order_data = get_result_data(
                        get_workflow_value(
                            result,
                            "order_result",
                            "order_details",
                            default={}
                        )
                    )

                    product_id = get_value(
                        order_data,
                        "product_id",
                        default=""
                    )

                    product_result = get_product_details(product_id)

                    st.session_state["analysis_completed"] = True
                    st.session_state["thread_id"] = new_thread_id
                    st.session_state["order_id"] = order_id.strip()
                    st.session_state["complaint_id"] = complaint_id.strip()
                    st.session_state["workflow_result"] = result
                    st.session_state["customer_result"] = customer_result
                    st.session_state["product_result"] = product_result
                    st.session_state["save_result"] = None

                    st.session_state["chat_history"] = [
                        {
                            "role": "user",
                            "content": initial_message.strip()
                        },
                        {
                            "role": "assistant",
                            "content": result.get(
                                "customer_response",
                                "The advisory response could not be generated."
                            )
                        }
                    ]

                    st.success("Complaint analysis completed.")

                except Exception as e:
                    st.error(f"Unable to analyse complaint: {e}")

    # ----------------------------------------------
    # DISPLAY ANALYSIS RESULT
    # ----------------------------------------------

    if st.session_state["analysis_completed"]:

        result = st.session_state["workflow_result"]

        eligibility = get_workflow_value(
            result,
            "eligibility_result",
            default={}
        ) or {}

        comparison = get_workflow_value(
            result,
            "comparison_result",
            default={}
        ) or {}

        order_result = get_workflow_value(
            result,
            "order_result",
            "order_details",
            default={}
        ) or {}

        order_data = get_result_data(order_result)

        customer_data = get_result_data(
            st.session_state["customer_result"]
        )

        product_data = get_result_data(
            st.session_state["product_result"]
        )

        complaint = get_workflow_value(
            result,
            "selected_complaint",
            "complaint_record",
            default={}
        ) or {}

        st.markdown("---")

        show_section(
            "Analysis Results",
            "Information retrieved and evaluated by the advisory workflow."
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            show_card(
                "ORDER ID",
                st.session_state["order_id"],
                "Customer order reference"
            )

        with col2:
            show_card(
                "COMPLAINT ID",
                st.session_state["complaint_id"],
                "Complaint reference"
            )

        with col3:
            show_card(
                "ELIGIBILITY STATUS",
                str(eligibility.get("status", "Not available")).replace(
                    "_", " "
                ).title(),
                "Policy evaluation result"
            )

        # ------------------------------------------
        # INFORMATION TABS
        # ------------------------------------------

        tab1, tab2, tab3, tab4 = st.tabs([
            "Customer Details",
            "Order Details",
            "Product Details",
            "Complaint Details"
        ])

        with tab1:
            st.markdown("### Customer Information")

            if customer_data:
                st.json(customer_data)
            else:
                st.info("Customer information is unavailable.")

        with tab2:
            st.markdown("### Order Information")

            if order_data:
                st.json(order_data)
            else:
                st.info("Order information is unavailable.")

        with tab3:
            st.markdown("### Product Information")

            if product_data:
                st.json(product_data)
            else:
                st.info("Product information is unavailable.")

        with tab4:
            st.markdown("### Complaint Information")

            if complaint:
                st.json(complaint)
            else:
                st.info(
                    "Selected complaint details are not available "
                    "in the workflow result."
                )

        # ------------------------------------------
        # ELIGIBILITY
        # ------------------------------------------

        st.markdown("---")
        show_section("Policy Eligibility")

        eligibility_status = eligibility.get(
            "status",
            "Not available"
        )

        display_status(eligibility_status)

        with st.expander("View Eligibility Details", expanded=True):
            st.json(eligibility)

        # ------------------------------------------
        # RESOLUTION OPTIONS
        # ------------------------------------------

        st.markdown("---")
        show_section(
            "Resolution Options",
            "The system compares possible options. It does not approve them."
        )

        recommendation = comparison.get(
            "recommendation",
            comparison.get(
                "advice_or_recommendation",
                "No recommendation available."
            )
        )

        st.info(recommendation)

        show_options(comparison)

        # ------------------------------------------
        # KNOWLEDGE RETRIEVAL
        # ------------------------------------------

        st.markdown("---")
        show_section("Retrieved Policy Information")

        knowledge = get_workflow_value(
            result,
            "retrieved_knowledge",
            default=[]
        )

        if knowledge:

            if isinstance(knowledge, list):
                for index, item in enumerate(knowledge, start=1):
                    with st.expander(
                        f"Policy Reference {index}"
                    ):
                        if isinstance(item, dict):
                            st.write(
                                "**Source:**",
                                item.get("source", "Not available")
                            )

                            st.write(
                                "**Page:**",
                                item.get("page", "Not available")
                            )

                            st.write(
                                item.get("content", item)
                            )
                        else:
                            st.write(item)

            else:
                st.write(knowledge)

        else:
            st.info("No policy information was retrieved.")

        # ------------------------------------------
        # RULES APPLIED
        # ------------------------------------------

        st.markdown("---")
        show_section("Rules Applied")

        rules = comparison.get("rules_applied", [])

        if rules:
            for rule in rules:
                st.markdown(f"- {rule}")
        else:
            st.info("No rules were returned.")

        # ------------------------------------------
        # MISSING INFORMATION
        # ------------------------------------------

        missing_info = comparison.get(
            "missing_information",
            eligibility.get("missing_information", [])
        )

        st.markdown("---")
        show_section("Missing Information")

        if missing_info:
            for item in missing_info:
                st.warning(item)
        else:
            st.success("No missing information was reported.")

        # ------------------------------------------
        # HUMAN REVIEW
        # ------------------------------------------

        st.markdown("---")
        show_section("Human Review")

        human_review = eligibility.get(
            "human_review_needed",
            comparison.get("human_review_needed", False)
        )

        if human_review:

            st.warning(
                "This complaint requires review by an authorised "
                "customer-care manager."
            )

            review_reasons = eligibility.get(
                "human_review_reasons",
                comparison.get("human_review_reasons", [])
            )

            for reason in review_reasons:
                st.markdown(f"- {reason}")

        else:
            st.success(
                "No additional human review requirement was reported "
                "by the eligibility result."
            )

        st.caption(
            "The advisory assistant cannot approve refunds, replacements, "
            "repairs or compensation. Final decisions remain with "
            "authorised managers."
        )

        # ------------------------------------------
        # SAVE ADVISORY
        # ------------------------------------------

        st.markdown("---")
        show_section("Save Advisory Result")

        st.write(
            "Save the current advisory result as a case record."
        )

        if st.button(
            "Save Advisory",
            use_container_width=True
        ):

            try:

                save_result = save_resolution_case(
                    eligibility,
                    comparison
                )

                st.session_state["save_result"] = save_result

                if save_result.get("success"):
                    st.success(
                        save_result.get(
                            "message",
                            "Advisory result saved successfully."
                        )
                    )
                    st.json(save_result)

                else:
                    st.warning(
                        save_result.get(
                            "message",
                            "The advisory result could not be saved."
                        )
                    )
                    st.json(save_result)

            except Exception as e:
                st.error(f"Unable to save advisory: {e}")


# --------------------------------------------------
# CUSTOMER CARE CHAT PAGE
# --------------------------------------------------

elif page == "Customer Care Chat":

    show_section(
        "Customer Care Chat",
        "Continue the conversation using the same complaint context."
    )

    if not st.session_state["analysis_completed"]:

        st.info(
            "Please complete a complaint analysis before starting "
            "the customer care conversation."
        )

        st.button(
            "Go to Complaint Analysis",
            on_click=open_complaint_page
        )

    else:

        st.markdown(
            f"**Order ID:** {st.session_state['order_id']}"
        )

        st.markdown(
            f"**Complaint ID:** {st.session_state['complaint_id']}"
        )

        st.markdown("---")

        # Display conversation history

        for message in st.session_state["chat_history"]:

            with st.chat_message(message["role"]):
                st.write(message["content"])

        # Chat input

        user_message = st.chat_input(
            "Type your follow-up message..."
        )

        if user_message:

            st.session_state["chat_history"].append({
                "role": "user",
                "content": user_message
            })

            with st.spinner("Preparing customer care response..."):

                try:

                    config = {
                        "configurable": {
                            "thread_id": st.session_state["thread_id"]
                        }
                    }

                    chat_state = {
                        "user_message": user_message,
                        "messages": [
                            HumanMessage(content=user_message)
                        ]
                    }

                    chat_result = complaint_workflow.invoke(
                        chat_state,
                        config=config
                    )

                    response = chat_result.get(
                        "customer_response",
                        "Sorry, I could not prepare a response."
                    )

                    st.session_state["chat_history"].append({
                        "role": "assistant",
                        "content": response
                    })

                    st.session_state["workflow_result"] = chat_result

                    st.rerun()

                except Exception as e:
                    st.error(f"Unable to generate response: {e}")


# --------------------------------------------------
# SAVED ADVISORY PAGE
# --------------------------------------------------

elif page == "Saved Advisory":

    show_section(
        "Saved Advisory",
        "Review advisory information saved during this session."
    )

    if st.session_state["analysis_completed"]:

        result = st.session_state["workflow_result"]

        eligibility = get_workflow_value(
            result,
            "eligibility_result",
            default={}
        ) or {}

        comparison = get_workflow_value(
            result,
            "comparison_result",
            default={}
        ) or {}

        col1, col2 = st.columns(2)

        with col1:
            show_card(
                "ORDER ID",
                st.session_state["order_id"],
                "Current advisory"
            )

        with col2:
            show_card(
                "COMPLAINT ID",
                st.session_state["complaint_id"],
                "Current advisory"
            )

        st.markdown("---")

        st.markdown("### Eligibility Summary")
        st.json(eligibility)

        st.markdown("### Resolution Comparison")
        st.json(comparison)

        st.markdown("### Customer Response")

        response = result.get(
            "customer_response",
            "No customer response available."
        )

        st.write(response)

        st.markdown("---")

        st.caption(
            "This page displays the current session's advisory. "
            "Saved case records are stored separately in "
            "data/saved_advisory_results.json."
        )

    else:

        st.info(
            "No advisory is available in this session. "
            "Analyse a complaint first."
        )

        st.button(
            "Open Complaint Analysis",
            on_click=open_complaint_page
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.markdown("---")

render_html("""
<div style="text-align:center;color:#756B5C;font-size:12px;padding:12px 10px;line-height:1.7;">
    <strong style="color:#8E7448;letter-spacing:1.5px;">✦ AURELIA ATELIER ✦</strong><br>
    Jewellery Customer Care | Complaint Resolution Advisory Agent<br>
    Synthetic Academic Case Study | Version 1.0<br>
    This system provides advisory recommendations only. All final resolution decisions require authorised human approval.
</div>
""")
