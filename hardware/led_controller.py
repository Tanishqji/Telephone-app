from config.setting import *
class LEDController:
    def __init__(self, gpio_pin=17):
        self.gpio_pin = gpio_pin
        self.blink_timer = None
        self.is_blinking = False
        self.hold_tune_process = None
        self.hold_tune_timer = None
        
        # Setup GPIO
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.gpio_pin, GPIO.OUT)
            GPIO.output(self.gpio_pin, GPIO.LOW)
            print(f"LED initialized on GPIO {self.gpio_pin}")
        except Exception as e:
            print(f"Error initializing LED: {e}")
    
    def continuous_glow(self):
        """Turn LED on continuously (idle state)"""
        try:
            self.stop_blinking()
            self.stop_hold_tune()
            GPIO.output(self.gpio_pin, GPIO.HIGH)
            print("LED: Continuous glow (idle)")
        except Exception as e:
            print(f"Error setting continuous glow: {e}")
    
    def start_blinking(self, interval=0.5):
        """Start blinking LED (call state)"""
        try:
            if self.is_blinking:
                return
                
            self.is_blinking = True
            self.blink_timer = QTimer()
            self.blink_timer.timeout.connect(self._toggle_led)
            self.blink_timer.start(int(interval * 1000))  # Convert to milliseconds
            print("LED: Started blinking (call state)")
        except Exception as e:
            print(f"Error starting blink: {e}")
    
    def stop_blinking(self):
        """Stop blinking and turn off LED"""
        try:
            if self.blink_timer and self.blink_timer.isActive():
                self.blink_timer.stop()
            self.is_blinking = False
            GPIO.output(self.gpio_pin, GPIO.LOW)
            print("LED: Stopped blinking")
        except Exception as e:
            print(f"Error stopping blink: {e}")
    
    def play_hold_tune(self):
        """Play hold tune when call is put on hold"""
        try:
            self.stop_hold_tune()
            
            if os.path.exists(HOLD_TUNE_PATH):
                print("Playing hold tune...")
                self.hold_tune_process = subprocess.Popen(["aplay", "-D", "sysdefault:CARD=vc4hdmi0", HOLD_TUNE_PATH])

                # Replay hold tune when it ends
                self.hold_tune_timer = QTimer()
                self.hold_tune_timer.timeout.connect(self._check_and_replay_hold_tune)
                self.hold_tune_timer.start(2000)  # Check every 2 seconds
            else:
                print("Hold tune file not found, playing fallback beep")
                self._play_fallback_hold_tune()
                
        except Exception as e:
            print(f"Error playing hold tune: {e}")
    
    def stop_hold_tune(self):
        """Stop hold tune"""
        try:
            if self.hold_tune_process:
                self.hold_tune_process.terminate()
                self.hold_tune_process = None
            if self.hold_tune_timer:
                self.hold_tune_timer.stop()
                self.hold_tune_timer = None
        except Exception as e:
            print(f"Error stopping hold tune: {e}")
    
    def _check_and_replay_hold_tune(self):
        """Check if hold tune finished and replay"""
        if (self.hold_tune_process and 
            self.hold_tune_process.poll() is not None):
            self.play_hold_tune()
    
    def _play_fallback_hold_tune(self):
        """Play fallback beep for hold"""
        try:
            self.hold_tune_process = subprocess.Popen([
                "speaker-test", 
                "-t", "sine", 
                "-f", "500",  # Different frequency for hold
                "-D", "default",
                "-l", "1"
            ])
            
            self.hold_tune_timer = QTimer()
            self.hold_tune_timer.timeout.connect(self._play_fallback_hold_tune)
            self.hold_tune_timer.start(3000)  # Beep every 3 seconds
            
        except Exception as e:
            print(f"Fallback hold tune failed: {e}")
    
    def _toggle_led(self):
        """Toggle LED state for blinking"""
        try:
            current_state = GPIO.input(self.gpio_pin)
            GPIO.output(self.gpio_pin, not current_state)
        except Exception as e:
            print(f"Error toggling LED: {e}")
    
    def cleanup(self):
        """Cleanup GPIO"""
        try:
            self.stop_blinking()
            self.stop_hold_tune()
            GPIO.cleanup(self.gpio_pin)
            print("LED cleanup completed")
        except Exception as e:
            print(f"Error during LED cleanup: {e}")
