import Foundation
import IOKit.hid

private let vendorID = 0x320F
private let productID = 0x5055
private let otaReportID: UInt32 = 5
private let reportSize = 64

private func intProperty(_ device: IOHIDDevice, _ key: CFString) -> Int? {
    guard let value = IOHIDDeviceGetProperty(device, key),
          CFGetTypeID(value) == CFNumberGetTypeID() else { return nil }
    var result = 0
    CFNumberGetValue((value as! CFNumber), .intType, &result)
    return result
}

private extension String {
    func leftPadded(to width: Int) -> String {
        count >= width ? self : String(repeating: "0", count: width - count) + self
    }
}

private func hex(_ bytes: [UInt8]) -> String {
    bytes.map { String($0, radix: 16, uppercase: true).leftPadded(to: 2) }
        .joined()
}

private func decodeHex(_ text: Substring) -> [UInt8]? {
    guard text.count % 2 == 0 else { return nil }
    var result: [UInt8] = []
    result.reserveCapacity(text.count / 2)
    var index = text.startIndex
    while index < text.endIndex {
        let next = text.index(index, offsetBy: 2)
        guard let byte = UInt8(text[index..<next], radix: 16) else { return nil }
        result.append(byte)
        index = next
    }
    return result
}

private func sendLine(_ text: String) {
    FileHandle.standardOutput.write((text + "\n").data(using: .utf8)!)
}

final class ReportQueue {
    var reports: [[UInt8]] = []
}

let manager = IOHIDManagerCreate(kCFAllocatorDefault, IOOptionBits(kIOHIDOptionsTypeNone))
IOHIDManagerSetDeviceMatching(manager, [
    kIOHIDVendorIDKey as String: vendorID,
    kIOHIDProductIDKey as String: productID,
] as CFDictionary)

guard IOHIDManagerOpen(manager, IOOptionBits(kIOHIDOptionsTypeNone)) == kIOReturnSuccess,
      let devices = IOHIDManagerCopyDevices(manager) as? Set<IOHIDDevice> else {
    fputs("Unable to enumerate Rainy75 HID devices.\n", stderr)
    exit(2)
}

// The OTA collection lives inside USB interface 2. macOS presents that
// interface through its keyboard top-level collection, distinguished by the
// 64-byte input and output reports. The normal keyboard interface is 8/1.
guard let device = devices.first(where: {
    intProperty($0, kIOHIDPrimaryUsagePageKey as CFString) == 0x01 &&
    intProperty($0, kIOHIDPrimaryUsageKey as CFString) == 0x06 &&
    intProperty($0, kIOHIDMaxInputReportSizeKey as CFString) == reportSize &&
    intProperty($0, kIOHIDMaxOutputReportSizeKey as CFString) == reportSize
}) else {
    fputs("Rainy75 OTA report interface was not found.\n", stderr)
    exit(3)
}

let openResult = IOHIDDeviceOpen(device, IOOptionBits(kIOHIDOptionsTypeNone))
guard openResult == kIOReturnSuccess else {
    fputs("Unable to open Rainy75 OTA report interface: \(openResult).\n", stderr)
    exit(4)
}
defer { IOHIDDeviceClose(device, IOOptionBits(kIOHIDOptionsTypeNone)) }

let queue = ReportQueue()
var inputBuffer = [UInt8](repeating: 0, count: 128)
inputBuffer.withUnsafeMutableBufferPointer { buffer in
    IOHIDDeviceRegisterInputReportCallback(
        device,
        buffer.baseAddress!,
        buffer.count,
        { context, _, _, _, reportID, report, length in
            guard reportID == otaReportID, let context else { return }
            let queue = Unmanaged<ReportQueue>.fromOpaque(context).takeUnretainedValue()
            var bytes = Array(UnsafeBufferPointer(start: report, count: length))
            if bytes.first != UInt8(otaReportID) {
                bytes.insert(UInt8(otaReportID), at: 0)
            }
            queue.reports.append(bytes)
        },
        Unmanaged.passUnretained(queue).toOpaque()
    )
}
IOHIDDeviceScheduleWithRunLoop(
    device, CFRunLoopGetCurrent(), CFRunLoopMode.defaultMode.rawValue
)
defer {
    IOHIDDeviceUnscheduleFromRunLoop(
        device, CFRunLoopGetCurrent(), CFRunLoopMode.defaultMode.rawValue
    )
}

sendLine("READY")

while let line = readLine() {
    let parts = line.split(separator: " ", maxSplits: 1)
    guard let command = parts.first else { continue }

    switch command {
    case "WRITE":
        guard parts.count == 2, var packet = decodeHex(parts[1]),
              packet.count == reportSize, packet.first == UInt8(otaReportID) else {
            sendLine("ERR invalid-packet")
            continue
        }
        let packetCount = packet.count
        let result = packet.withUnsafeMutableBytes { bytes in
            IOHIDDeviceSetReport(
                device,
                kIOHIDReportTypeOutput,
                CFIndex(otaReportID),
                bytes.baseAddress!.assumingMemoryBound(to: UInt8.self),
                packetCount
            )
        }
        result == kIOReturnSuccess ? sendLine("OK") : sendLine("ERR \(result)")

    case "READ":
        guard parts.count == 2, let timeoutMs = Int(parts[1]), timeoutMs >= 0 else {
            sendLine("ERR invalid-timeout")
            continue
        }
        if queue.reports.isEmpty {
            let deadline = Date().addingTimeInterval(Double(timeoutMs) / 1000.0)
            while queue.reports.isEmpty && Date() < deadline {
                CFRunLoopRunInMode(CFRunLoopMode.defaultMode, 0.01, true)
            }
        }
        if queue.reports.isEmpty {
            sendLine("TIMEOUT")
        } else {
            sendLine("DATA " + hex(queue.reports.removeFirst()))
        }

    case "CLOSE":
        sendLine("BYE")
        exit(0)

    default:
        sendLine("ERR unknown-command")
    }
}
