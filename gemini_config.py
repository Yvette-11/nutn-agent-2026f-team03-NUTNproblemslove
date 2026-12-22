"""Gemini routing shared by the CLI, browser and multi-agent adapter."""
import os
import re
from pathlib import Path

from google import genai
from langchain_google_genai import ChatGoogleGenerativeAI

ENV = Path(__file__).with_name(".env")
MODEL = re.compile(r"gemini-[a-z0-9.\-]+")
PREFERRED = ("gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite",
             "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-2.5-flash-lite")


class LiveError(RuntimeError):
    """Safe diagnostic, never include raw provider messages or secrets."""


def diagnostic(exc):
    if isinstance(exc, LiveError):
        return str(exc)
    msg = str(exc).upper()
    for terms, hint in [
        (("404", "NOT_FOUND"), "404 找不到模型。請核對後端、模型 ID 和專案存取權。Vertex AI 也需確認地區。"),
        (("API_KEY_INVALID", "API KEY NOT VALID", "401", "UNAUTHENTICATED"), "金鑰或認證無效，請更新 .env 或重新登入 ADC。"),
        (("BILLING_DISABLED",), "專案未啟用計費，請確認使用的專案。"),
        (("403", "PERMISSION_DENIED"), "403 存取遭拒，請確認 API、專案與金鑰權限。"),
        (("429", "RESOURCE_EXHAUSTED"), "429 已達配額或速率限制，請稍後再試。"),
        (("DEFAULT CREDENTIALS",), "找不到 Vertex AI ADC，請設定本機應用程式預設憑證。"),
        (("TIMEOUT", "TIMED OUT", "504"), "連線逾時，請稍後再試。"),
        (("503", "UNAVAILABLE"), "503 模型服務暫時無法使用。"),
        (("400", "INVALID_ARGUMENT"), "400 請確認模型支援工具呼叫及結構化輸出。"),
        (("LIVE_FAIL",), "模型未完成指定的唯讀工具呼叫，請確認是宿舍冷氣問題。"),
    ]:
        if any(term in msg for term in terms):
            return hint
    return "Gemini 呼叫未完成，請檢查網路、模型及回答格式。"


class Settings:
    def __init__(self):
        values = {}
        if ENV.is_file():
            for line in ENV.read_text(encoding="utf-8-sig").splitlines():
                key, sep, val = line.partition("=")
                if sep and not key.strip().startswith("#"):
                    values[key.strip()] = val.strip().strip('"\'')
        def get(key):
            return os.getenv(key, values.get(key, "")).strip()
        self.key = get("GEMINI_API_KEY") or get("GOOGLE_API_KEY")
        self.project = get("GOOGLE_CLOUD_PROJECT")
        self.location = get("GOOGLE_CLOUD_LOCATION") or "global"
        self.backend = get("GEMINI_BACKEND").lower() or "auto"
        if self.backend == "auto":
            self.backend = "developer" if self.key or not self.project else "vertex"
        self.model = get("GEMINI_MODEL").removeprefix("models/")

    def validate(self):
        if self.backend == "developer":
            if not self.key:
                raise LiveError("MISSING_CONFIG：請在 BG/.env 填入 GEMINI_API_KEY 後重試。")
        elif self.backend == "vertex":
            if not self.project or not self.model:
                raise LiveError("MISSING_CONFIG：Vertex AI 需要 GOOGLE_CLOUD_PROJECT、GEMINI_MODEL 及 ADC。")
        else:
            raise LiveError("MISSING_CONFIG：GEMINI_BACKEND 請使用 auto、developer 或 vertex。")
        if self.model and not MODEL.fullmatch(self.model):
            raise LiveError("模型 ID 格式錯誤，請使用 gemini- 開頭的名稱。")

    def available(self):
        self.validate()
        if self.backend == "vertex":
            return [self.model]
        try:
            with genai.Client(vertexai=False, api_key=self.key,
                              http_options={"timeout": 15000, "retry_options": {"attempts": 1}}) as client:
                models = {(m.name or "").removeprefix("models/") for m in client.models.list()
                          if "generateContent" in (m.supported_actions or [])}
        except Exception as exc:
            raise LiveError(diagnostic(exc)) from None
        return [m for m in PREFERRED if m in models] + sorted(
            m for m in models if MODEL.fullmatch(m) and m not in PREFERRED
            and not re.search("image|audio|tts|robotics|live|embedding|computer-use", m))

    def resolve(self):
        self.validate()
        if self.backend == "developer":
            models = self.available()
            if self.model and self.model not in models:
                raise LiveError("指定模型不在此金鑰的文字生成清單。請按「檢查模型」並更新 .env 的 GEMINI_MODEL。")
            if not self.model:
                self.model = next((m for m in PREFERRED if m in models), "")
                if not self.model:
                    raise LiveError("未找到預設 Flash 模型，請檢查模型清單並設定 GEMINI_MODEL。")
        return self

    def chat(self, timeout=120):
        self.validate()
        if not self.model:
            raise LiveError("MISSING_CONFIG：尚未選擇模型。")
        params = dict(model=self.model, max_retries=0, timeout=timeout, temperature=1.0)
        if self.backend == "developer":
            return ChatGoogleGenerativeAI(**params, vertexai=False, api_key=self.key)
        return ChatGoogleGenerativeAI(**params, vertexai=True, project=self.project,
                                      location=self.location, api_key=None)
