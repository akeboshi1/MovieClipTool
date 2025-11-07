class CameraManager {
    static instance = null;
    
    constructor() {
        if (CameraManager.instance) {
            return CameraManager.instance;
        }
        CameraManager.instance = this;
        
        this.stream = null;
        this.mediaRecorder = null;
        this.recordedChunks = [];
        this.isRecording = false;
    }

    // 获取单例实例
    static getInstance() {
        if (!CameraManager.instance) {
            CameraManager.instance = new CameraManager();
        }
        return CameraManager.instance;
    }

    // 1. 开启摄像头
    async startCamera(options = {}) {
        try {
            const defaultOptions = {
                video: {
                    width: { ideal: 1280 },
                    height: { ideal: 720 },
                    facingMode: 'user'
                },
                audio: true
            };

            const constraintOptions = [
                defaultOptions,
                { video: true, audio: true },
                { video: true }
            ];

            for (const option of constraintOptions) {
                try {
                    this.stream = await navigator.mediaDevices.getUserMedia(option);
                    return {
                        success: true,
                        stream: this.stream,
                        message: '摄像头开启成功'
                    };
                } catch (error) {
                    console.error('尝试摄像头配置失败:', error);
                }
            }

            throw new Error('无法启动摄像头');
        } catch (error) {
            return {
                success: false,
                error: error.message,
                message: '摄像头开启失败'
            };
        }
    }

    // 2. 获取stream
    getStream() {
        return this.stream;
    }

    // 3. 关闭摄像头
    stopCamera() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
            return {
                success: true,
                message: '摄像头已关闭'
            };
        }
        return {
            success: false,
            message: '摄像头未开启'
        };
    }

    // 4. 开启录制
    async startRecording(options = {}) {
        if (!this.stream) {
            return {
                success: false,
                message: '请先开启摄像头'
            };
        }

        try {
            const defaultOptions = {
                mimeType: this.getBestRecordingFormat(),
                videoBitsPerSecond: 1000000,
                audioBitsPerSecond: 128000
            };

            const recordingOptions = { ...defaultOptions, ...options };
            
            this.recordedChunks = [];
            this.mediaRecorder = new MediaRecorder(this.stream, recordingOptions);
            
            return new Promise((resolve) => {
                this.mediaRecorder.ondataavailable = (event) => {
                    if (event.data.size > 0) {
                        this.recordedChunks.push(event.data);
                    }
                };

                this.mediaRecorder.onstop = () => {
                    this.isRecording = false;
                };

                this.mediaRecorder.start(1000);
                this.isRecording = true;
                
                resolve({
                    success: true,
                    message: '开始录制'
                });
            });
        } catch (error) {
            return {
                success: false,
                error: error.message,
                message: '录制失败'
            };
        }
    }

    // 5. 结束录制并获取文件
    async stopRecording() {
        if (!this.mediaRecorder || !this.isRecording) {
            return {
                success: false,
                message: '未在录制中'
            };
        }

        return new Promise((resolve) => {
            this.mediaRecorder.onstop = async () => {
                const mimeType = this.mediaRecorder.mimeType || 'video/webm';
                const blob = new Blob(this.recordedChunks, { type: mimeType });
                
                // 验证视频文件
                const validation = await this.validateVideo(blob);
                
                resolve({
                    success: true,
                    blob: blob,
                    validation: validation,
                    message: '录制完成'
                });
            };

            this.mediaRecorder.stop();
        });
    }

    // 获取最佳录制格式
    getBestRecordingFormat() {
        const preferredFormats = [
            // 'video/mp4; codecs="avc1.42E01E"', // 首选：MP4 + H.264
            'video/mp4',                       // 备选：MP4（默认编码器）
            // 'video/webm; codecs="vp8"',        // 备选：WebM + VP8
            // 'video/webm; codecs="vp9"',        // 备选：WebM + VP9
            // 'video/webm'                       // 最后选择：WebM（默认编码器）
        ];

        for (const format of preferredFormats) {
            if (MediaRecorder.isTypeSupported(format)) {
                return format;
            }
        }
        return null;
    }

    // 验证视频文件
    async validateVideo(blob) {
        return new Promise((resolve) => {
            const video = document.createElement('video');
            const url = URL.createObjectURL(blob);
            
            video.onloadedmetadata = () => {
                const isValid = video.duration > 0 && video.videoWidth > 0 && video.videoHeight > 0;
                URL.revokeObjectURL(url);
                
                resolve({
                    isValid,
                    duration: video.duration,
                    width: video.videoWidth,
                    height: video.videoHeight
                });
            };
            
            video.onerror = () => {
                URL.revokeObjectURL(url);
                resolve({
                    isValid: false,
                    error: '视频文件无效'
                });
            };
            
            video.src = url;
            video.load();
        });
    }
}

// 导出单例
export default CameraManager; 