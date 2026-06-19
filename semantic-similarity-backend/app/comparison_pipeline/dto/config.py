from dataclasses import dataclass


@dataclass
class Config:
    domain: str
    detail: str
    method: str
    model: str
    reasoning_effort: str
    temperature: float
    max_tokens: int
    metrics_enabled: bool
    run_mode: str
    filter: str

    @classmethod
    def from_request(cls, args):
        return cls(
            domain=args.get("domain", "movie"),
            detail=args.get("detail", "moderate"),
            method=args.get("method", "both").lower(),
            model=args.get("model", "gpt-4o"),
            reasoning_effort=args.get("reasoning_effort", "low"),
            temperature=float(args.get("temperature", 0)),
            max_tokens=int(args.get("max_tokens", 5000)),
            metrics_enabled=args.get("metrics", "true").lower() == "true",
            run_mode=args.get("run_mode", "func"),
            filter=args.get("filter", "*")
        )
