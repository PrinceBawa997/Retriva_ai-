import streamlit as st
import requests


BACKEND_URL = "http://127.0.0.1:8000"


st.set_page_config(
    page_title="Retriva AI",
    page_icon="🤖",
    layout="wide"
)


# ---------------- SESSION ----------------

if "token" not in st.session_state:
    st.session_state.token = None

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False



# ---------------- API FUNCTIONS ----------------


def auth_header():

    return {
        "Authorization":
        f"Bearer {st.session_state.token}"
    }



def register(username, password):

    return requests.post(
        f"{BACKEND_URL}/register",
        json={
            "username": username,
            "password": password
        }
    )



def login(username, password):

    return requests.post(
        f"{BACKEND_URL}/login",
        json={
            "username": username,
            "password": password
        }
    )



def upload_pdf(file):

    return requests.post(
        f"{BACKEND_URL}/file",
        headers=auth_header(),
        files={
            "file":
            (
                file.name,
                file,
                "application/pdf"
            )
        }
    )



def ask_question(question):

    return requests.post(
        f"{BACKEND_URL}/answer question",
        headers=auth_header(),
        json={
            "question":question
        }
    )



def generate_ppt(topic, slides):

    return requests.post(
        f"{BACKEND_URL}/ppt",
        headers=auth_header(),
        json={
            "topic":topic,
            "slides":slides
        }
    )



def generate_summary(topic):

    return requests.post(
        f"{BACKEND_URL}/summary",
        headers=auth_header(),
        json={
            "text":topic
        }
    )



def generate_quiz(topic):

    return requests.post(
        f"{BACKEND_URL}/quiz",
        headers=auth_header(),
        json={
            "quiz_topic":topic
        }
    )



# ---------------- LOGIN / REGISTER ----------------


if not st.session_state.logged_in:


    st.title("🤖 Retriva AI")
    st.subheader(
        "AI RAG Assistant"
    )


    option = st.selectbox(
        "Choose",
        [
            "Login",
            "Register"
        ]
    )


    username = st.text_input(
        "Username"
    )


    password = st.text_input(
        "Password",
        type="password"
    )



    if option=="Register":


        if st.button("Create Account"):


            response = register(
                username,
                password
            )


            if response.status_code==200:

                st.success(
                    "Account created"
                )

            else:

                st.error(
                    response.json()
                )



    else:


        if st.button("Login"):


            response = login(
                username,
                password
            )


            if response.status_code==200:


                data=response.json()


                st.session_state.token = (
                    data["access_token"]
                )

                st.session_state.logged_in=True


                st.success(
                    "Login successful"
                )

                st.rerun()


            else:

                st.error(
                    response.json()
                )



# ---------------- MAIN APP ----------------


else:


    st.sidebar.title(
        "Lexa AI"
    )


    if st.sidebar.button("Logout"):

        st.session_state.token=None
        st.session_state.logged_in=False

        st.rerun()



    st.title(
        "🤖 Retriva AI - RAG Assistant"
    )


    # ---------------- PDF ----------------


    st.header(
        "📄 Upload PDF"
    )


    pdf = st.file_uploader(
        "Upload your PDF",
        type=["pdf"]
    )


    if pdf:


        if st.button("Upload PDF"):


            with st.spinner(
                "Processing PDF..."
            ):


                response = upload_pdf(pdf)


            if response.status_code==200:

                st.success(
                    "PDF uploaded successfully"
                )

            else:

                st.error(
                    response.text
                )



    # ---------------- QUESTION ANSWER ----------------


    st.header(
        "💬 Ask Question"
    )


    question = st.text_area(
        "Ask anything from PDF"
    )


    if st.button("Ask AI"):


        if question:


            with st.spinner(
                "Retriva AI thinking..."
            ):


                response = ask_question(
                    question
                )


            if response.status_code==200:


                data=response.json()


                st.subheader(
                    "Answer"
                )


                answer=data.get(
                    "answer",
                    data.get("text")
                )


                st.write(answer)



            else:

                st.error(
                    response.text
                )



    # ---------------- PPT ----------------


    st.header(
        "📊 Generate PPT"
    )


    ppt_topic=st.text_input(
        "PPT Topic"
    )


    slides=st.number_input(
        "Number of slides",
        1,
        20,
        5
    )


    if st.button(
        "Generate PPT"
    ):


        if ppt_topic:


            response=generate_ppt(
                ppt_topic,
                slides
            )


            if response.status_code==200:


                st.success(
                    "PPT created"
                )


                st.download_button(
                    "Download PPT",
                    response.content,
                    "Retriva_AI_Presentation.pptx",
                    "application/vnd.openxmlformats-officedocument.presentationml.presentation"
                )


            else:

                st.error(
                    response.text
                )



    # ---------------- SUMMARY ----------------

    # ---------------- QUIZ ----------------

    st.header("❓ Generate Quiz")

    if "quiz_data" not in st.session_state:
        st.session_state.quiz_data = None

    quiz_topic = st.text_input(
        "Quiz Topic"
    )

    if st.button("Generate Quiz"):

        if quiz_topic:

            response = generate_quiz(
                quiz_topic
            )

            if response.status_code == 200:

                st.session_state.quiz_data = response.json()

                st.success(
                    "Quiz generated successfully"
                )


            else:

                st.error(
                    response.text
                )

    # Display Quiz

    if st.session_state.quiz_data:

        quiz_data = st.session_state.quiz_data

        st.subheader(
            "Answer the questions"
        )

        user_answers = []

        for i, q in enumerate(
                quiz_data["quiz"]
        ):
            st.write(
                f"### {i + 1}. {q['question']}"
            )

            answer = st.radio(
                "Choose your answer",
                q["options"],
                key=f"question_{i}"
            )

            user_answers.append(answer)

        if st.button("Submit Quiz"):

            score = 0

            results = []

            for i, q in enumerate(
                    quiz_data["quiz"]
            ):

                correct = q["answer"]

                selected = user_answers[i]

                if selected == correct:
                    score += 1

                results.append(
                    {
                        "question": q["question"],
                        "your_answer": selected,
                        "correct_answer": correct
                    }
                )

            st.success(
                f"Your Score: {score}/{len(quiz_data['quiz'])}"
            )

            st.subheader(
                "Correct Answers"
            )

            for index, result in enumerate(
                    results,
                    start=1
            ):
                st.write(
                    f"""
                    **{index}. {result['question']}**

                    Your Answer:
                    {result['your_answer']}

                    Correct Answer:
                    {result['correct_answer']}
                    """
                            )