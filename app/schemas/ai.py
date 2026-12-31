from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=10000
    )


class TokenUsage(BaseModel):

    input_tokens: int = 0

    output_tokens: int = 0

    thinking_tokens: int = 0

    total_tokens: int = 0


class GenerateResponse(BaseModel):

    answer: str

    model: str

    response_time: float

    usage: TokenUsage