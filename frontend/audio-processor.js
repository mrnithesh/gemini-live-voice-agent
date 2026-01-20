/**
 * AudioWorklet processor for low-latency microphone capture.
 * Converts Float32 audio samples to 16-bit PCM and sends them to the main thread.
 */
class AudioProcessor extends AudioWorkletProcessor {
    constructor() {
        super();
        this.bufferSize = 2048;
        this.buffer = new Float32Array(this.bufferSize);
        this.bufferIndex = 0;
    }

    /**
     * Convert Float32 samples to 16-bit PCM
     */
    float32ToPcm16(float32Array) {
        const pcm16 = new Int16Array(float32Array.length);
        for (let i = 0; i < float32Array.length; i++) {
            const s = Math.max(-1, Math.min(1, float32Array[i]));
            pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
        }
        return pcm16;
    }

    /**
     * Process audio samples from the microphone
     */
    process(inputs, outputs, parameters) {
        const input = inputs[0];
        
        if (input && input.length > 0) {
            const channelData = input[0]; // Mono channel
            
            // Accumulate samples into buffer
            for (let i = 0; i < channelData.length; i++) {
                this.buffer[this.bufferIndex++] = channelData[i];
                
                // When buffer is full, send to main thread
                if (this.bufferIndex >= this.bufferSize) {
                    const pcmData = this.float32ToPcm16(this.buffer);
                    this.port.postMessage({
                        type: 'audio',
                        data: pcmData.buffer
                    }, [pcmData.buffer]);
                    
                    // Reset buffer
                    this.buffer = new Float32Array(this.bufferSize);
                    this.bufferIndex = 0;
                }
            }
        }
        
        // Return true to keep the processor running
        return true;
    }
}

registerProcessor('audio-processor', AudioProcessor);
