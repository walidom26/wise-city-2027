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



def test_voice_endpoint_configuration_rejects_loopback_and_missing_public_urls(monkeypatch):
    from backend.app.main import configured_livekit_public_url, configured_turn_public_host

    monkeypatch.setenv("LIVEKIT_PUBLIC_URL", "")
    assert configured_livekit_public_url() == ""
    monkeypatch.setenv("LIVEKIT_PUBLIC_URL", "wss://voice.example.invalid")
    assert configured_livekit_public_url() == "wss://voice.example.invalid"

    for host in ("127.0.0.1", "::1", "localhost", ""):
        monkeypatch.setenv("TURN_PUBLIC_HOST", host)
        assert configured_turn_public_host() == ""
    monkeypatch.setenv("TURN_PUBLIC_HOST", "turn.example.invalid")
    assert configured_turn_public_host() == "turn.example.invalid"


def test_voice_endpoint_configuration_rejects_host_injection(monkeypatch):
    from backend.app.main import configured_turn_public_host

    for host in ("turn.example.invalid/path", "turn.example.invalid?x=1", "turn.example.invalid\\n"):
        monkeypatch.setenv("TURN_PUBLIC_HOST", host)
        assert configured_turn_public_host() == ""
