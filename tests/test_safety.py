import pytest

from auto_doser.application.safety import SafetyValidator
from auto_doser.domain.safety import SafetyLimits
from auto_doser.exceptions import UnsafeCalibrationError, UnsafeDoseError


@pytest.fixture
def validator() -> SafetyValidator:
    limits = SafetyLimits(
        max_single_dose_ml=20.0,
        max_continuous_runtime_seconds=120.0,
        min_calibration_ml_per_second=0.01,
        max_calibration_ml_per_second=10.0,
        max_daily_volume_ml=100.0,
    )

    return SafetyValidator(limits)


def test_valid_dose_is_allowed(
    validator: SafetyValidator,
) -> None:
    validator.validate_dose(
        volume_ml=5.0,
        calibration_ml_per_second=0.5,
    )


def test_zero_volume_is_rejected(
    validator: SafetyValidator,
) -> None:
    with pytest.raises(
        UnsafeDoseError,
        match="greater than zero",
    ):
        validator.validate_dose(
            volume_ml=0.0,
            calibration_ml_per_second=0.5,
        )


def test_negative_volume_is_rejected(
    validator: SafetyValidator,
) -> None:
    with pytest.raises(
        UnsafeDoseError,
        match="greater than zero",
    ):
        validator.validate_dose(
            volume_ml=-1.0,
            calibration_ml_per_second=0.5,
        )


def test_dose_above_max_single_dose_is_rejected(
    validator: SafetyValidator,
) -> None:
    with pytest.raises(
        UnsafeDoseError,
        match="maximum single dose",
    ):
        validator.validate_dose(
            volume_ml=20.1,
            calibration_ml_per_second=0.5,
        )


def test_dose_at_max_single_dose_is_allowed(
    validator: SafetyValidator,
) -> None:
    validator.validate_dose(
        volume_ml=20.0,
        calibration_ml_per_second=1.0,
    )








def test_calibration_at_minimum_is_allowed(
    validator: SafetyValidator,
) -> None:
    validator.validate_dose(
        volume_ml=1.0,
        calibration_ml_per_second=0.01,
    )


def test_calibration_at_maximum_is_allowed(
    validator: SafetyValidator,
) -> None:
    validator.validate_dose(
        volume_ml=1.0,
        calibration_ml_per_second=10.0,
    )





def test_dose_at_max_runtime_is_allowed(
    validator: SafetyValidator,
) -> None:
    validator.validate_dose(
        volume_ml=12.0,
        calibration_ml_per_second=0.1,
    )

def test_calibration_below_minimum_is_rejected() -> None:
    validator = SafetyValidator(
        SafetyLimits(
            max_single_dose_ml=20.0,
            max_continuous_runtime_seconds=120.0,
            min_calibration_ml_per_second=0.01,
            max_calibration_ml_per_second=10.0,
            max_daily_volume_ml=100.0,
        )
    )

    with pytest.raises(
        UnsafeCalibrationError,
        match="Pump calibration is outside allowed limits.",
    ):
        validator.validate_calibration(0.001)


def test_calibration_above_maximum_is_rejected() -> None:
    validator = SafetyValidator(
        SafetyLimits(
            max_single_dose_ml=20.0,
            max_continuous_runtime_seconds=120.0,
            min_calibration_ml_per_second=0.01,
            max_calibration_ml_per_second=10.0,
            max_daily_volume_ml=100.0,
        )
    )

    with pytest.raises(
        UnsafeCalibrationError,
        match="Pump calibration is outside allowed limits.",
    ):
        validator.validate_calibration(10.1)