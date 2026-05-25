from Model.chains.summary_chain import run_summary


result = run_summary(
    "Public feedback emphasized clearer implementation timelines, stronger "
    "privacy safeguards, and more support for smaller organizations."
)

print(result["summary"])
