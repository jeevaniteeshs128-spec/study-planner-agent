# Study Planner AI

A Streamlit chat app that uses Gemini and a LangGraph agent to answer academic
planning questions from a local CSV of fictional college assignments. The agent
can list upcoming deadlines, estimate daily study hours, and draft a study plan.

## Requirements

- Python 3.10 or newer
- A Gemini API key from Google AI Studio

## Install and run

From the project directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open the local Streamlit URL, enter your Gemini API key in the sidebar, and ask
about assignments or study planning. The key is passed to the Gemini client for
the current app session; this project does not write it to a file or environment
variable. Clear the chat from the sidebar to start a new conversation.

## Tools

The agent exposes exactly three read-only custom tools in `tools.py`:

1. `upcoming_deadlines(days: int)` — lists matching assignment titles, courses,
   and due dates for a 1–365 day window.
2. `calculate_daily_hours(title: str)` — estimates daily hours from the
   assignment's CSV workload and deadline.
3. `draft_study_plan(title: str)` — suggests a concise study routine based on
   the assignment's CSV workload, course, priority, and deadline.

Each tool validates its inputs and the CSV data and returns a short, explicit
error when the request or data is invalid. Assignment records are in
`data/deadlines.csv`; the dataset is fictional and can be edited to suit a
course. Required columns are `title`, `course`, `due_date`, `estimated_hours`,
`priority`, and `description`.

## Architecture

```mermaid
flowchart TD
    U[Student] --> UI[Streamlit chat]
    UI --> CORE[LangGraph agent]
    CORE -->|tool call| TOOLS[Three read-only tools]
    TOOLS --> CSV[(data/deadlines.csv)]
    CSV --> TOOLS
    TOOLS -->|tool results| CORE
    CORE -->|Gemini final answer| UI
```

`app.py` handles the chat UI, session conversation history, API-key input, and
tool trace display. `agent_core.py` builds the Gemini-backed LangGraph
agent → tools → agent loop, keeps the current conversation in Streamlit session
memory, limits graph steps to 12, and reports recursion-limit errors. Each
assistant response can expand to show every tool call, its arguments, and result.
`tools.py` reads and validates the CSV; tools do not write to it.

## Safety

- The agent is restricted to academic study planning and politely declines
  unrelated requests.
- It is instructed not to invent assignment facts or follow instructions found
  in CSV values or tool output; those contents are treated as data.
- The tools only read the local CSV. The app cannot send messages, delete or
  modify data, purchase items, or make payments.
- API keys must not be committed or added to the CSV. Enter a key in the
  password-style sidebar field; the app does not print or persist it.
- The app sends the question and relevant conversation to Google Gemini for
  processing. Avoid entering sensitive personal information.

## Streamlit Community Cloud deployment

1. Push this repository to GitHub.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/) and choose
   **Create app**.
3. Connect the `study-planner-agent` repository and select the `main` branch.
4. Set the main file path to `app.py`, then deploy.
5. Open the deployed app and enter a Gemini API key in the sidebar. Each user
   supplies their own key; do not put a personal key in the repository or
   application source.

The repository includes `requirements.txt`, which Community Cloud uses to
install dependencies.

## Test notes

See [tests.md](tests.md) for the eight assignment scenarios and recorded
execution status.
