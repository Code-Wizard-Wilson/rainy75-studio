import Foundation
import IOKit.hid

private let vendorID = 0x320F
private let productIDs = [0x5055, 0x5088]
private let reportSize = 32
private let rgbChannel: UInt8 = 3

func intProperty(_ device: IOHIDDevice, _ key: CFString) -> Int? {
    guard let value = IOHIDDeviceGetProperty(device, key), CFGetTypeID(value) == CFNumberGetTypeID() else { return nil }
    var result = 0
    CFNumberGetValue((value as! CFNumber), .intType, &result)
    return result
}

func findDevice() -> IOHIDDevice? {
    let manager = IOHIDManagerCreate(kCFAllocatorDefault, IOOptionBits(kIOHIDOptionsTypeNone))
    IOHIDManagerSetDeviceMatchingMultiple(manager, productIDs.map { productID in
        [kIOHIDVendorIDKey as String: vendorID,
         kIOHIDProductIDKey as String: productID] as CFDictionary
    } as CFArray)
    guard IOHIDManagerOpen(manager, IOOptionBits(kIOHIDOptionsTypeNone)) == kIOReturnSuccess,
          let devices = IOHIDManagerCopyDevices(manager) as? Set<IOHIDDevice> else { return nil }
    return devices.first {
        intProperty($0, kIOHIDPrimaryUsagePageKey as CFString) == 0xFF60 &&
        intProperty($0, kIOHIDPrimaryUsageKey as CFString) == 0x61
    }
}

final class HIDSession {
    let device: IOHIDDevice
    var input = [UInt8](repeating: 0, count: reportSize)
    var response: [UInt8]?

    init(device: IOHIDDevice) throws {
        self.device = device
        let result = IOHIDDeviceOpen(device, IOOptionBits(kIOHIDOptionsTypeNone))
        guard result == kIOReturnSuccess else {
            throw NSError(domain: "rainy75", code: Int(result), userInfo: [NSLocalizedDescriptionKey: "Could not open keyboard. Close VIA and retry."])
        }
        input.withUnsafeMutableBufferPointer { buffer in
            IOHIDDeviceRegisterInputReportCallback(device, buffer.baseAddress!, buffer.count, { context, _, _, _, _, report, length in
                guard let context else { return }
                let session = Unmanaged<HIDSession>.fromOpaque(context).takeUnretainedValue()
                session.response = Array(UnsafeBufferPointer(start: report, count: length))
            }, Unmanaged.passUnretained(self).toOpaque())
        }
        IOHIDDeviceScheduleWithRunLoop(device, CFRunLoopGetCurrent(), CFRunLoopMode.defaultMode.rawValue)
    }

    deinit {
        IOHIDDeviceUnscheduleFromRunLoop(device, CFRunLoopGetCurrent(), CFRunLoopMode.defaultMode.rawValue)
        IOHIDDeviceClose(device, IOOptionBits(kIOHIDOptionsTypeNone))
    }

    func exchange(_ command: [UInt8], timeout: TimeInterval = 1.0, requireResponse: Bool = true) throws -> [UInt8] {
        response = nil
        var output = [UInt8](repeating: 0, count: reportSize)
        for (index, byte) in command.prefix(reportSize).enumerated() { output[index] = byte }
        let result = output.withUnsafeMutableBytes { bytes in
            IOHIDDeviceSetReport(device, kIOHIDReportTypeOutput, 0, bytes.baseAddress!.assumingMemoryBound(to: UInt8.self), reportSize)
        }
        guard result == kIOReturnSuccess else {
            throw NSError(domain: "rainy75", code: Int(result), userInfo: [NSLocalizedDescriptionKey: "HID write failed: \(result)"])
        }
        let deadline = Date().addingTimeInterval(timeout)
        while response == nil && Date() < deadline {
            CFRunLoopRunInMode(CFRunLoopMode.defaultMode, 0.02, true)
        }
        if let response { return response }
        if requireResponse {
            throw NSError(domain: "rainy75", code: 1, userInfo: [NSLocalizedDescriptionKey: "Keyboard did not respond"])
        }
        return []
    }

    func get(_ id: UInt8) throws -> [UInt8] { try exchange([0x08, rgbChannel, id]) }
    func set(_ id: UInt8, _ bytes: [UInt8]) throws { _ = try exchange([0x07, rgbChannel, id] + bytes) }
    func save() throws { _ = try exchange([0x09, rgbChannel], timeout: 0.15, requireResponse: false) }
}

func byte(_ text: String, name: String) throws -> UInt8 {
    guard let value = Int(text), (0...255).contains(value) else {
        throw NSError(domain: "rainy75", code: 2, userInfo: [NSLocalizedDescriptionKey: "\(name) must be 0...255"])
    }
    return UInt8(value)
}

func hexToHSV(_ text: String) throws -> (UInt8, UInt8) {
    let value = text.trimmingCharacters(in: CharacterSet(charactersIn: "#"))
    guard value.count == 6, let rgb = Int(value, radix: 16) else {
        throw NSError(domain: "rainy75", code: 3, userInfo: [NSLocalizedDescriptionKey: "Color must look like #RRGGBB"])
    }
    let r = Double((rgb >> 16) & 0xFF) / 255.0
    let g = Double((rgb >> 8) & 0xFF) / 255.0
    let b = Double(rgb & 0xFF) / 255.0
    let maxV = max(r, g, b), minV = min(r, g, b), delta = maxV - minV
    var hue = 0.0
    if delta != 0 {
        if maxV == r { hue = 60.0 * ((g - b) / delta).truncatingRemainder(dividingBy: 6.0) }
        else if maxV == g { hue = 60.0 * (((b - r) / delta) + 2.0) }
        else { hue = 60.0 * (((r - g) / delta) + 4.0) }
    }
    if hue < 0 { hue += 360.0 }
    let saturation = maxV == 0 ? 0 : delta / maxV
    return (UInt8((hue / 360.0 * 255.0).rounded()), UInt8((saturation * 255.0).rounded()))
}

func usage() {
    print("""
rainy75ctl status
rainy75ctl color '#RRGGBB'
rainy75ctl brightness 0-9
rainy75ctl effect 0-18
rainy75ctl speed 0-4
rainy75ctl off
rainy75ctl on
rainy75ctl solid '#RRGGBB' [brightness]
""")
}

do {
    guard CommandLine.arguments.count >= 2 else { usage(); exit(0) }
    guard let device = findDevice() else {
        throw NSError(domain: "rainy75", code: 4, userInfo: [NSLocalizedDescriptionKey: "Rainy75 Raw HID interface not found"])
    }
    let session = try HIDSession(device: device)
    let command = CommandLine.arguments[1].lowercased()

    switch command {
    case "status":
        let p = try session.exchange([0x01])
        let brightness = try session.get(1)[3]
        let effect = try session.get(2)[3]
        let speed = try session.get(3)[3]
        let color = try session.get(4)
        print("VIA protocol: \(Int(p[1]) << 8 | Int(p[2]))")
        print("Brightness: \(brightness)")
        print("Effect: \(effect)")
        print("Speed: \(speed)")
        print("Color HSV: \(color[3]), \(color[4])")
    case "color":
        guard CommandLine.arguments.count >= 3 else { usage(); exit(2) }
        let (h, s) = try hexToHSV(CommandLine.arguments[2])
        try session.set(4, [h, s]); try session.save()
        print("Color set to \(CommandLine.arguments[2])")
    case "brightness":
        guard CommandLine.arguments.count >= 3 else { usage(); exit(2) }
        let value = try byte(CommandLine.arguments[2], name: "Brightness"); guard value <= 9 else { throw NSError(domain: "rainy75", code: 5, userInfo: [NSLocalizedDescriptionKey: "Brightness must be 0...9"]) }
        try session.set(1, [value]); try session.save()
        print("Brightness set to \(value)")
    case "effect":
        guard CommandLine.arguments.count >= 3 else { usage(); exit(2) }
        let value = try byte(CommandLine.arguments[2], name: "Effect"); guard value <= 18 else { throw NSError(domain: "rainy75", code: 6, userInfo: [NSLocalizedDescriptionKey: "Effect must be 0...18"]) }
        try session.set(2, [value]); try session.save()
        print("Effect set to \(value)")
    case "speed":
        guard CommandLine.arguments.count >= 3 else { usage(); exit(2) }
        let value = try byte(CommandLine.arguments[2], name: "Speed"); guard value <= 4 else { throw NSError(domain: "rainy75", code: 7, userInfo: [NSLocalizedDescriptionKey: "Speed must be 0...4"]) }
        try session.set(3, [value]); try session.save()
        print("Speed set to \(value)")
    case "off":
        try session.set(2, [0]); try session.save(); print("RGB off")
    case "on":
        try session.set(2, [1]); try session.save(); print("RGB on")
    case "solid":
        guard CommandLine.arguments.count >= 3 else { usage(); exit(2) }
        let (h, s) = try hexToHSV(CommandLine.arguments[2])
        let brightness: UInt8 = CommandLine.arguments.count >= 4 ? try byte(CommandLine.arguments[3], name: "Brightness") : 7
        guard brightness <= 9 else { throw NSError(domain: "rainy75", code: 8, userInfo: [NSLocalizedDescriptionKey: "Brightness must be 0...9"]) }
        try session.set(2, [1])
        try session.set(4, [h, s])
        try session.set(1, [brightness])
        try session.save()
        print("Solid \(CommandLine.arguments[2]), brightness \(brightness)")
    default:
        usage(); exit(2)
    }
} catch {
    fputs("Error: \(error.localizedDescription)\n", stderr)
    exit(1)
}
