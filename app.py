import json
import requests
import streamlit as st
from streamlit_ace import st_ace

st.set_page_config(page_title="CodeArena", page_icon="💻", layout="wide")


@st.cache_data
def load_problems():
  with open("problems.json", "r") as f:
    return json.load(f)


problems = load_problems()

# Sidebar: Problem Selector
st.sidebar.title("💻 CodeArena")
problem_titles = [
    f"{p['id']}. {p['title']} ({p['difficulty']})" for p in problems
]
selected_title = st.sidebar.selectbox("Choose a Problem", problem_titles)
problem = problems[problem_titles.index(selected_title)]

# Split Screen Layout (Left: Problem, Right: Code Editor)
left_col, right_col = st.columns([1, 1.3], gap="large")

with left_col:
  st.title(f"{problem['id']}. {problem['title']}")
  badge_color = (
      "green"
      if problem["difficulty"] == "Easy"
      else "orange"
      if problem["difficulty"] == "Medium"
      else "red"
  )
  st.markdown(f"**Difficulty:** :{badge_color}[{problem['difficulty']}]")
  st.markdown("---")
  st.markdown(problem["description"])

  st.subheader("Sample Test Cases")
  for idx, tc in enumerate(problem["test_cases"][:2], 1):
    st.code(
        f"Input: {tc['input']}\nExpected Output: {tc['expected']}",
        language="text",
    )

with right_col:
  st.subheader("Python 3 Editor")
  user_code = st_ace(
      value=problem["starter_code"],
      language="python",
      theme="monokai",
      height=340,
      font_size=15,
      key=f"editor_{problem['id']}",
  )

  run_btn = st.button("▶️ Run & Submit Code", type="primary")

  if run_btn:
    # Build a test runner script that evaluates the user's function against hidden test cases
    test_script = f"""
import json
{user_code}

test_cases = {json.dumps(problem['test_cases'])}
results = []
for tc in test_cases:
    try:
        actual = {problem['function_name']}(*tc["input"])
        results.append({{"passed": actual == tc["expected"], "input": tc["input"], "expected": tc["expected"], "actual": actual}})
    except Exception as e:
        results.append({{"passed": False, "error": str(e)}})
print(json.dumps(results))
"""
    with st.spinner("Running test cases in sandbox..."):
      res = requests.post(
          "https://emkc.org",
          json={
              "language": "python",
              "version": "3.10.0",
              "files": [{"content": test_script}],
          },
          timeout=10,
      ).json()

    run_output = res.get("run", {})
    if run_output.get("stderr"):
      st.error("Runtime / Syntax Error:")
      st.code(run_output["stderr"], language="text")
    else:
      try:
        test_results = json.loads(run_output.get("stdout", "[]"))
        passed_count = sum(1 for r in test_results if r.get("passed"))
        total_count = len(test_results)

        if passed_count == total_count:
          st.success(f"🎉 Accepted! Passed {passed_count}/{total_count} test cases.")
          st.balloons()
        else:
          st.warning(f"⚠️ Passed {passed_count}/{total_count} test cases.")

        for i, r in enumerate(test_results, 1):
          if r.get("passed"):
            st.write(f"✅ **Test Case {i}:** Passed")
          elif "error" in r:
            st.write(f"❌ **Test Case {i}:** Error — `{r['error']}`")
          else:
            st.write(
                f"❌ **Test Case {i}:** Input `{r['input']}` | Expected"
                f" `{r['expected']}`, Got `{r['actual']}`"
            )
      except Exception:
        st.error("Could not parse output.")
