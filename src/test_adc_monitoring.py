import pytest
from src.lib.test_base import TestBase
from src.lib.can_interface import CANInterface
from src.lib.diagnostic_interface import DiagnosticInterface
import time

class TestADCMonitoring(TestBase):
    """Test cases for ADC (Analog-to-Digital Converter) monitoring"""
    
    def setup(self):
        """Test setup - initialize interfaces"""
        self.can_interface = CANInterface(
            channel='can0',
            bitrate=500000
        )
        self.diag_interface = DiagnosticInterface(self.can_interface)
        
    def teardown(self):
        """Test cleanup"""
        if hasattr(self, 'can_interface'):
            self.can_interface.close()
    
    def read_adc_value(self, channel: int) -> tuple:
        """
        Read ADC value from specified channel
        
        Args:
            channel: ADC channel number
            
        Returns:
            Tuple of (success, ADC value)
        """
        # Using DID range 0xF200-0xF2FF for ADC channels
        did = 0xF200 + channel
        return self.diag_interface.read_data_by_identifier(did)
    
    def test_battery_voltage_monitoring(self):
        """Test battery voltage ADC monitoring"""
        BATTERY_ADC_CHANNEL = 0x00
        
        # Read battery voltage ADC
        success, adc_data = self.read_adc_value(BATTERY_ADC_CHANNEL)
        self.validate_response(success, True, "Reading battery voltage ADC")
        
        # Convert ADC value to voltage (example conversion)
        if adc_data and len(adc_data) >= 2:
            adc_value = (adc_data[0] << 8) | adc_data[1]
            voltage = (adc_value * 5.0) / 4096  # Assuming 12-bit ADC with 5V reference
            
            # Store voltage for analysis
            self.set_test_data('battery_voltage', voltage)
            
            # Validate voltage is within expected range
            assert 9.0 <= voltage <= 16.0, f"Battery voltage {voltage}V out of range"
    
    def test_temperature_sensor_monitoring(self):
        """Test temperature sensor ADC monitoring"""
        TEMP_ADC_CHANNEL = 0x01
        
        # Read temperature ADC
        success, adc_data = self.read_adc_value(TEMP_ADC_CHANNEL)
        self.validate_response(success, True, "Reading temperature ADC")
        
        # Convert ADC value to temperature (example conversion)
        if adc_data and len(adc_data) >= 2:
            adc_value = (adc_data[0] << 8) | adc_data[1]
            temp = (adc_value * 3.3 / 4096 - 0.5) * 100  # Example conversion for LM35
            
            # Store temperature for analysis
            self.set_test_data('temperature', temp)
            
            # Validate temperature is within expected range
            assert -40 <= temp <= 125, f"Temperature {temp}°C out of range"
    
    def test_potentiometer_monitoring(self):
        """Test potentiometer ADC monitoring"""
        POT_ADC_CHANNEL = 0x02
        
        # Take multiple readings to check stability
        readings = []
        for _ in range(5):
            success, adc_data = self.read_adc_value(POT_ADC_CHANNEL)
            self.validate_response(success, True, "Reading potentiometer ADC")
            
            if adc_data and len(adc_data) >= 2:
                adc_value = (adc_data[0] << 8) | adc_data[1]
                readings.append(adc_value)
            time.sleep(0.1)
        
        # Calculate average and variation
        avg_reading = sum(readings) / len(readings)
        max_variation = max(abs(r - avg_reading) for r in readings)
        
        # Store readings for analysis
        self.set_test_data('pot_readings', readings)
        
        # Validate readings stability
        assert max_variation < 50, f"Potentiometer readings unstable: variation={max_variation}"
    
    def test_adc_noise_level(self):
        """Test ADC noise level on a specific channel"""
        NOISE_TEST_CHANNEL = 0x03
        NUM_SAMPLES = 100
        
        readings = []
        # Take multiple rapid readings
        for _ in range(NUM_SAMPLES):
            success, adc_data = self.read_adc_value(NOISE_TEST_CHANNEL)
            if success and adc_data and len(adc_data) >= 2:
                adc_value = (adc_data[0] << 8) | adc_data[1]
                readings.append(adc_value)
        
        # Calculate statistics
        avg_value = sum(readings) / len(readings)
        noise_pp = max(readings) - min(readings)  # Peak-to-peak noise
        
        # Store noise analysis
        self.set_test_data('adc_noise_pp', noise_pp)
        
        # Validate noise level
        assert noise_pp < 20, f"ADC noise level too high: {noise_pp} counts peak-to-peak"