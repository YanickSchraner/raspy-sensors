import time
import board
import adafruit_bme680
import qwiic_pir
#import qwiic_tmf882x

# Initialize I2C bus
i2c = board.I2C()
bme688 = adafruit_bme680.Adafruit_BME680_I2C(i2c, address=0x77)
pir = qwiic_pir.QwiicPIR()
#dtof = qwiic_tmf882x.QwiicTMF882x()

if not pir.begin():
    print("PIR Sensor not detected")

while True:
    print(f"Temp: {bme688.temperature:.1f} C")
    print(f"Motion: {'YES' if pir.get_object_detected() else 'NO'}")
    
    # Get distance from center zone of dToF
    #results = dtof.get_results()
    results = None
    if results:
        print(f"Distance: {results.distance_mm[0]} mm")
        
    time.sleep(1)
