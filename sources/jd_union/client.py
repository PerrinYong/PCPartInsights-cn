#!/usr/bin/env python3
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Union, cast


API_ENDPOINT = "https://api.jd.com/routerjson"

JSONScalar = Union[str, int, float, bool, None]
JSONValue = Union[JSONScalar, List["JSONValue"], Dict[str, "JSONValue"]]
JSONObject = Dict[str, JSONValue]


class JdUnionApiError(RuntimeError):
    """Raised when JD Union API request fails."""

    code: Optional[str]

    def __init__(self, message: str, code: Optional[str] = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class JdUnionConfig:
    app_key: str
    app_secret: str
    access_token: Optional[str] = None
    version: str = "1.0"
    format: str = "json"
    sign_method: str = "md5"
    timeout_seconds: int = 20
    max_retries: int = 3
    retry_base_seconds: float = 1.0

    @staticmethod
    def from_env() -> "JdUnionConfig":
        app_key = os.getenv("JD_UNION_APP_KEY", "").strip()
        app_secret = os.getenv("JD_UNION_APP_SECRET", "").strip()
        access_token = os.getenv("JD_UNION_ACCESS_TOKEN", "").strip() or None

        if not app_key or not app_secret:
            raise ValueError(
                "Missing JD credentials. Required env vars: JD_UNION_APP_KEY and JD_UNION_APP_SECRET"
            )

        return JdUnionConfig(
            app_key=app_key,
            app_secret=app_secret,
            access_token=access_token,
            timeout_seconds=int(os.getenv("JD_UNION_TIMEOUT_SECONDS", "20")),
            max_retries=int(os.getenv("JD_UNION_MAX_RETRIES", "3")),
            retry_base_seconds=float(os.getenv("JD_UNION_RETRY_BASE_SECONDS", "1.0")),
        )


class JdUnionClient:
    config: JdUnionConfig

    def __init__(self, config: JdUnionConfig) -> None:
        self.config = config

    def call(
        self, method: str, biz_params: JSONObject, require_auth: bool = False
    ) -> JSONObject:
        if not method:
            raise ValueError("method is required")

        if require_auth and not self.config.access_token:
            raise ValueError("access_token is required for this API")

        system_params: Dict[str, str] = {
            "method": method,
            "app_key": self.config.app_key,
            "timestamp": self._timestamp(),
            "format": self.config.format,
            "v": self.config.version,
            "sign_method": self.config.sign_method,
            "360buy_param_json": json.dumps(
                biz_params, ensure_ascii=False, separators=(",", ":")
            ),
        }

        if require_auth and self.config.access_token:
            system_params["access_token"] = self.config.access_token

        system_params["sign"] = self._sign(system_params)
        payload = urllib.parse.urlencode(system_params).encode("utf-8")
        return self._request_with_retry(payload)

    def _request_with_retry(self, payload: bytes) -> JSONObject:
        attempt = 0
        last_error: Optional[Exception] = None

        while attempt < self.config.max_retries:
            attempt += 1
            try:
                req = urllib.request.Request(
                    API_ENDPOINT,
                    data=payload,
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"
                    },
                    method="POST",
                )
                with urllib.request.urlopen(
                    req, timeout=self.config.timeout_seconds
                ) as resp:
                    raw_obj = resp.read()
                raw_bytes = cast(bytes, raw_obj)
                raw = raw_bytes.decode("utf-8")

                loaded_obj = cast(object, json.loads(raw))
                if not isinstance(loaded_obj, dict):
                    raise JdUnionApiError("JD response is not an object")

                body = _json_object(loaded_obj)
                self._raise_if_business_error(body)
                return body
            except (
                urllib.error.URLError,
                urllib.error.HTTPError,
                json.JSONDecodeError,
                JdUnionApiError,
            ) as err:
                last_error = err
                if attempt >= self.config.max_retries:
                    break
                time.sleep(self.config.retry_base_seconds * float(2 ** (attempt - 1)))

        raise JdUnionApiError(
            "JD Union API failed after retries: {}".format(last_error)
        )

    def _sign(self, params: Dict[str, str]) -> str:
        sorted_keys = sorted(k for k in params.keys() if k != "sign")
        parts: List[str] = []
        for key in sorted_keys:
            parts.append("{}{}".format(key, params[key]))
        base = "{}{}{}".format(
            self.config.app_secret, "".join(parts), self.config.app_secret
        )
        return hashlib.md5(base.encode("utf-8")).hexdigest().upper()

    @staticmethod
    def _timestamp() -> str:
        gmt8 = timezone(timedelta(hours=8))
        return datetime.now(gmt8).strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _raise_if_business_error(body: JSONObject) -> None:
        error_response = body.get("error_response")
        if isinstance(error_response, dict):
            code = _as_text(error_response.get("code"))
            msg = _as_text(
                error_response.get("zh_desc")
                or error_response.get("msg")
                or "unknown error"
            )
            raise JdUnionApiError(
                "JD gateway error {}: {}".format(code, msg), code=code
            )

        code = body.get("code")
        if code is not None and _as_text(code) not in ("200", "0"):
            raise JdUnionApiError(
                "JD business error {}: {}".format(
                    _as_text(code), _as_text(body.get("message"))
                ),
                code=_as_text(code),
            )


def _as_text(value: JSONValue) -> str:
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _json_object(value: Dict[object, object]) -> JSONObject:
    out: JSONObject = {}
    for k, v in value.items():
        if isinstance(k, str):
            out[k] = _json_value(v)
    return out


def _json_value(value: object) -> JSONValue:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, list):
        return [_json_value(item) for item in value]
    if isinstance(value, dict):
        converted: Dict[str, JSONValue] = {}
        for k, v in value.items():
            if isinstance(k, str):
                converted[k] = _json_value(v)
        return converted
    return str(value)
