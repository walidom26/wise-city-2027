from backend.app.main import voice_capability_status


def test_voice_capabilities_do_not_claim_unconfigured_services_are_active(monkeypatch):
    for name in (
        "LIVEKIT_API_KEY",
        "LIVEKIT_API_SECRET",
        "LIVEKIT_PUBLIC_URL",
        "TURN_SHARED_SECRET",
        "TURN_PUBLIC_HOST",
    ):
        monkeypatch.delenv(name, raising=False)

    status = voice_capability_status()

    assert status["configured"] is False
    assert status["media_active"] is None
    assert status["turn_configured"] is False
    assert status["url"] is None


def test_voice_capabilities_report_configuration_separately_from_runtime_health(monkeypatch):
    monkeypatch.setenv("LIVEKIT_API_KEY", "wise-city-key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "wise-city-secret")
    monkeypatch.setenv("LIVEKIT_PUBLIC_URL", "wss://voice.example.invalid")
    monkeypatch.setenv("TURN_SHARED_SECRET", "wise-city-turn-secret")
    monkeypatch.setenv("TURN_PUBLIC_HOST", "turn.example.invalid")

    status = voice_capability_status()

    assert status["configured"] is True
    assert status["media_active"] is None
    assert status["turn_configured"] is True
    assert status["url"] == "wss://voice.example.invalid"
    assert "not a live connectivity" in status["note"]


def test_loopback_turn_host_is_not_reported_as_publicly_configured(monkeypatch):
    monkeypatch.setenv("TURN_SHARED_SECRET", "wise-city-turn-secret")
    monkeypatch.setenv("TURN_PUBLIC_HOST", "127.0.0.1")

    status = voice_capability_status()

    assert status["turn_configured"] is False
