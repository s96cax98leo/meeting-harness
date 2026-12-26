// Core/SegmentAudioFormat.swift —— 一個段落裡一路聲音的 PCM 格式（recorder-fixes capture spec C-4.1.21）。
// AVAssetWriterInput 只照第一個緩衝的格式解讀之後的資料：同一段裡換了取樣率會變調（48 → 24 kHz 成兩倍速），而且不報錯。
// 平時格式變更會換段；但睡醒後晚到的聲音可能以新格式落在舊段，1 秒內再變一次格式也不換段，所以寫檔前先轉成這段原本的格式。
import AVFoundation
import CoreMedia
import Foundation

struct SegmentAudioFormat {
    /// 相接的緩衝共用一個轉換器：重新取樣要看前後的內容，逐個分開轉會在每個交界產生雜音。
    private struct Run {
        let input: AVAudioFormat
        let converter: AVAudioConverter
        let start: CMTime
        var framesIn = 0
        var framesOut = 0
    }
    /// 時間戳與推算的位置相差超過這麼多就重新起算（秒）。
    private static let maxDrift = 0.005

    private var target: (format: AVAudioFormat, description: CMFormatDescription)?
    private var run: Run?
    /// 轉不了而照原樣交出的緩衝數。
    private(set) var failures = 0

    /// 回要寫進這段的緩衝：格式與第一個相同就原樣交出，不同就轉好再交；轉換器還沒湊滿一批時回 nil，下一次一起交出。
    /// 轉換器會留住最後約 1 毫秒，換回原格式或時間戳跳開時不補出。
    mutating func matched(_ sb: CMSampleBuffer) -> CMSampleBuffer? {
        guard let description = CMSampleBufferGetFormatDescription(sb),
              CMAudioFormatDescriptionGetStreamBasicDescription(description)?.pointee.mFormatID == kAudioFormatLinearPCM else { return sb }
        let input = AVAudioFormat(cmAudioFormatDescription: description)
        guard let target else {
            target = (input, description)
            return sb
        }
        if Self.samePCM(input, target.format) {
            run = nil
            return sb
        }
        do {
            return try converted(sb, from: input, to: target.format, description: target.description)
        } catch {
            run = nil
            failures += 1
            return sb
        }
    }

    private static func samePCM(_ a: AVAudioFormat, _ b: AVAudioFormat) -> Bool {
        let x = a.streamDescription.pointee, y = b.streamDescription.pointee
        return x.mSampleRate == y.mSampleRate && x.mChannelsPerFrame == y.mChannelsPerFrame
            && x.mFormatFlags == y.mFormatFlags && x.mBitsPerChannel == y.mBitsPerChannel
    }

    private struct ConversionError: Error {}

    private mutating func converted(_ sb: CMSampleBuffer, from input: AVAudioFormat, to output: AVAudioFormat,
                                    description: CMFormatDescription) throws -> CMSampleBuffer? {
        let pts = CMSampleBufferGetPresentationTimeStamp(sb)
        let frames = CMSampleBufferGetNumSamples(sb)
        guard pts.isNumeric, frames > 0,
              let source = AVAudioPCMBuffer(pcmFormat: input, frameCapacity: AVAudioFrameCount(frames)) else { throw ConversionError() }
        source.frameLength = AVAudioFrameCount(frames)
        guard CMSampleBufferCopyPCMDataIntoAudioBufferList(sb, at: 0, frameCount: Int32(frames),
                                                           into: source.mutableAudioBufferList) == noErr else { throw ConversionError() }

        var r = try continuing(input, at: pts) ?? Self.makeRun(input, output, start: pts)
        let capacity = AVAudioFrameCount((Double(frames) * output.sampleRate / input.sampleRate).rounded(.up)) + 1024
        guard let out = AVAudioPCMBuffer(pcmFormat: output, frameCapacity: capacity) else { throw ConversionError() }
        var pending: AVAudioPCMBuffer? = source
        var problem: NSError?
        let status = r.converter.convert(to: out, error: &problem) { _, state in
            defer { pending = nil }
            state.pointee = pending == nil ? .noDataNow : .haveData
            return pending
        }
        guard status != .error else { throw problem ?? ConversionError() }
        let at = CMTimeAdd(r.start, CMTime(value: CMTimeValue(r.framesOut), timescale: CMTimeScale(output.sampleRate)))
        r.framesIn += frames
        r.framesOut += Int(out.frameLength)
        run = r
        return out.frameLength == 0 ? nil : try Self.sample(out, description: description, at: at)
    }

    /// 接得上的那個轉換器；格式不同或時間戳跳開時回 nil。
    private func continuing(_ input: AVAudioFormat, at pts: CMTime) -> Run? {
        guard let r = run, Self.samePCM(r.input, input) else { return nil }
        let expected = r.start.seconds + Double(r.framesIn) / input.sampleRate
        return abs(pts.seconds - expected) <= Self.maxDrift ? r : nil
    }

    private static func makeRun(_ input: AVAudioFormat, _ output: AVAudioFormat, start: CMTime) throws -> Run {
        guard let converter = AVAudioConverter(from: input, to: output) else { throw ConversionError() }
        if input.channelCount == 1, output.channelCount > 1 {
            converter.channelMap = Array(repeating: 0, count: Int(output.channelCount))     // 單聲道放進每一個聲道
        } else if input.channelCount > output.channelCount {
            converter.downmix = true
        }
        return Run(input: input, converter: converter, start: start)
    }

    private static func sample(_ buffer: AVAudioPCMBuffer, description: CMFormatDescription, at pts: CMTime) throws -> CMSampleBuffer {
        var timing = CMSampleTimingInfo(duration: CMTime(value: 1, timescale: CMTimeScale(buffer.format.sampleRate)),
                                        presentationTimeStamp: pts, decodeTimeStamp: .invalid)
        var made: CMSampleBuffer?
        guard CMSampleBufferCreate(allocator: kCFAllocatorDefault, dataBuffer: nil, dataReady: false, makeDataReadyCallback: nil,
                                   refcon: nil, formatDescription: description, sampleCount: CMItemCount(buffer.frameLength),
                                   sampleTimingEntryCount: 1, sampleTimingArray: &timing, sampleSizeEntryCount: 0,
                                   sampleSizeArray: nil, sampleBufferOut: &made) == noErr, let made,
              CMSampleBufferSetDataBufferFromAudioBufferList(made, blockBufferAllocator: kCFAllocatorDefault,
                                                             blockBufferMemoryAllocator: kCFAllocatorDefault, flags: 0,
                                                             bufferList: buffer.audioBufferList) == noErr else { throw ConversionError() }
        return made
    }
}
