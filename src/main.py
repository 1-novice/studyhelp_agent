import asyncio
from src.core.workflow import job_workflow
from src.core.state import create_initial_state
from src.models.job import JobStatus


async def main():
    print("StudyHelp Agent - Job Processing Demo")
    print("=" * 50)

    state = create_initial_state(
        job_id="JOB-20260430-DEMO001",
        student_id="S-DEMO001",
        subject="数学",
        trace_id="trace-demo-001"
    )

    state["metadata"] = {
        "file_path": "demo_math_homework.png",
        "file_type": "png",
        "grade": "初中一年级",
        "job_type": "课后作业"
    }

    print(f"Initial state created:")
    print(f"  Job ID: {state['job_id']}")
    print(f"  Student ID: {state['student_id']}")
    print(f"  Subject: {state['subject']}")
    print(f"  Status: {state['status']}")
    print()

    print("Processing workflow...")
    result = await job_workflow.process(state)

    print(f"\nFinal state:")
    print(f"  Status: {result.get('status')}")
    print(f"  Job: {result.get('job')}")
    print(f"  Evaluation: {result.get('evaluation')}")
    print(f"  Feedback: {result.get('feedback')}")
    print(f"  Error: {result.get('error')}")

    print("\n" + "=" * 50)
    print("Demo completed!")


if __name__ == "__main__":
    asyncio.run(main())
