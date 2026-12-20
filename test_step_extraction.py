from support.service import SupportService

service = SupportService()

message = (
    "I already checked the idle connections and "
    "reviewed the connection pool configuration. "
    "Everything looks fine. It is still not working "
    "and I am getting frustrated."
)

steps = service._extract_tried_steps(message)

print("Detected troubleshooting steps:")

for index, step in enumerate(steps, start=1):
    print(f"{index}. {step}")

assert steps == [
    "Checked idle connections",
    "Reviewed connection pool configuration"
]

print("\nTest passed!")