from flask import Flask, request, send_file, send_from_directory, jsonify
from flask_cors import CORS
import os
import tempfile
import subprocess
import logging
import traceback
from werkzeug.utils import secure_filename
import zipfile
import math
import json

# 尝试导入PIL库，如果失败则提供错误信息
try:
    from PIL import Image, ImageDraw
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("警告: PIL库未安装，圆形裁切功能将不可用。请运行: pip install Pillow")

app = Flask(__name__)
CORS(app)  # 启用CORS支持
app.config['UPLOAD_FOLDER'] = 'static/video'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 设置FFmpeg路径
FFMPEG_PATH = r"F:\ffmpeg-2025-05-12-git-8ce32a7cbb-full_build\bin\ffmpeg.exe"
FFPROBE_PATH = r"F:\ffmpeg-2025-05-12-git-8ce32a7cbb-full_build\bin\ffprobe.exe"

# 检查FFmpeg是否存在
if not os.path.exists(FFMPEG_PATH):
    logger.error(f"FFmpeg not found at {FFMPEG_PATH}")
    raise FileNotFoundError(f"FFmpeg not found at {FFMPEG_PATH}")

# 检查FFprobe是否存在
if not os.path.exists(FFPROBE_PATH):
    logger.warning(f"FFprobe not found at {FFPROBE_PATH}, video info detection may be limited")
    FFPROBE_PATH = None

def get_exercise_folders():
    """获取video目录下的所有手指操文件夹"""
    video_dir = os.path.join('static', 'video')
    if not os.path.exists(video_dir):
        return []
    
    # 获取所有以shouzhicao_开头的文件夹
    folders = [f for f in os.listdir(video_dir) 
              if os.path.isdir(os.path.join(video_dir, f)) 
              and f.startswith('shouzhicao_')]
    
    # 提取文件夹编号并排序
    exercises = []
    for folder in folders:
        try:
            exercise_id = int(folder.split('_')[1])
            exercises.append({
                'id': exercise_id,
                'folder': folder,
                'description': f'手指操第{exercise_id}套训练'
            })
        except (IndexError, ValueError):
            continue
    
    return sorted(exercises, key=lambda x: x['id'])

def get_videos_in_folder(folder_name):
    """获取指定文件夹中的所有视频文件"""
    folder_path = os.path.join('static', 'video', folder_name)
    if not os.path.exists(folder_path):
        return []
    
    # 获取所有mp4文件并按数字排序
    videos = []
    for file in os.listdir(folder_path):
        if file.endswith('.mp4'):
            try:
                # 假设文件名格式为 "数字_数字.mp4"
                num = int(file.split('_')[0])
                videos.append({
                    'filename': file,
                    'number': num
                })
            except (IndexError, ValueError):
                continue
    
    return sorted(videos, key=lambda x: x['number'])

@app.route('/')
def index():
    return app.send_static_file('video-crop.html')

@app.route('/video-tools')
def video_tools():
    return app.send_static_file('video_tools.html')

@app.route('/png-resizer')
def png_resizer():
    return app.send_static_file('png-resizer.html')

@app.route('/batch-image-processor')
def batch_image_processor():
    return app.send_static_file('batch-image-processor.html')

@app.route('/video-frame-extractor')
def video_frame_extractor():
    return app.send_static_file('video-frame-extractor.html')

@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static'),
                             'favicon.ico', mimetype='image/vnd.microsoft.icon')

@app.route('/process-video', methods=['POST'])
def process_video():
    try:
        # 检查是否有文件上传
        if 'video' not in request.files:
            return jsonify({'error': '没有上传视频文件'}), 400
        
        video_file = request.files['video']
        if video_file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        # 获取参数
        start_time = float(request.form.get('start_time', 0))
        end_time = float(request.form.get('end_time', 0))
        crop_x = int(request.form.get('crop_x', 0))
        crop_y = int(request.form.get('crop_y', 0))
        crop_width = int(request.form.get('crop_width', 0))
        crop_height = int(request.form.get('crop_height', 0))
        target_width = int(request.form.get('target_width', 0))
        target_height = int(request.form.get('target_height', 0))
        playback_speed = float(request.form.get('playback_speed', 1.0))
        
        logger.info(f"处理视频请求: start={start_time}, end={end_time}, crop=({crop_x},{crop_y},{crop_width},{crop_height}), target=({target_width},{target_height}), speed={playback_speed}")
        
        # 计算原始时长和导出时长
        original_duration = end_time - start_time
        export_duration = original_duration / playback_speed
        logger.info(f"时长计算: 原始时长={original_duration:.2f}秒, 倍速={playback_speed}x, 导出时长={export_duration:.2f}秒")
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as temp_input:
            video_file.save(temp_input.name)
            input_path = temp_input.name
            logger.info(f"保存输入视频到: {input_path}")
        
        # 创建输出临时文件
        output_path = tempfile.mktemp(suffix='.mp4')
        logger.info(f"输出路径: {output_path}")
        
        try:
            # 构建FFmpeg命令
            # 如果倍速不是1.0，添加setpts滤镜来调整播放速度
            if playback_speed != 1.0:
                # 处理音频倍速，FFmpeg的atempo滤镜最大支持2.0倍速
                if playback_speed > 2.0:
                    # 对于超过2.0的倍速，使用多个atempo滤镜串联
                    atempo_filters = []
                    remaining_speed = playback_speed
                    while remaining_speed > 2.0:
                        atempo_filters.append('atempo=2.0')
                        remaining_speed /= 2.0
                    if remaining_speed > 1.0:
                        atempo_filters.append(f'atempo={remaining_speed}')
                    audio_filter = ','.join(atempo_filters)
                else:
                    audio_filter = f'atempo={playback_speed}'
                
                # 计算倍速后的时间范围
                # 由于setpts滤镜会改变时间戳，我们需要调整时间裁剪参数
                adjusted_start_time = start_time / playback_speed
                adjusted_end_time = end_time / playback_speed
                
                # 使用setpts滤镜调整播放速度，同时保持音频同步
                command = [
                    FFMPEG_PATH,
                    '-i', input_path,
                    '-ss', str(adjusted_start_time),
                    '-to', str(adjusted_end_time),
                    '-filter_complex', f'[0:v]crop={crop_width}:{crop_height}:{crop_x}:{crop_y},scale={target_width}:{target_height},setpts={1/playback_speed}*PTS[v];[0:a]{audio_filter}[a]',
                    '-map', '[v]',
                    '-map', '[a]',
                    '-c:v', 'libx264',
                    '-preset', 'medium',
                    '-crf', '23',
                    '-c:a', 'aac',
                    '-b:a', '128k',
                    '-y',  # 覆盖输出文件
                    output_path
                ]
                
                logger.info(f"倍速处理: 原始时间范围={start_time}-{end_time}, 调整后时间范围={adjusted_start_time}-{adjusted_end_time}")
            else:
                # 正常速度，不需要倍速处理
                command = [
                    FFMPEG_PATH,
                    '-i', input_path,
                    '-ss', str(start_time),
                    '-to', str(end_time),
                    '-vf', f'crop={crop_width}:{crop_height}:{crop_x}:{crop_y},scale={target_width}:{target_height}',
                    '-c:v', 'libx264',
                    '-preset', 'medium',
                    '-crf', '23',
                    '-c:a', 'aac',
                    '-b:a', '128k',
                    '-y',  # 覆盖输出文件
                    output_path
                ]
            
            logger.info(f"执行FFmpeg命令: {' '.join(command)}")
            
            # 执行FFmpeg命令
            result = subprocess.run(command, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"FFmpeg错误: {result.stderr}")
            
            # 检查输出文件是否存在
            if not os.path.exists(output_path):
                raise Exception("输出文件未生成")
            
            # 发送处理后的视频
            return send_file(
                output_path,
                mimetype='video/mp4',
                as_attachment=True,
                download_name='processed_video.mp4'
            )
            
        finally:
            # 清理临时文件
            try:
                if os.path.exists(input_path):
                    os.unlink(input_path)
                    logger.info(f"清理输入文件: {input_path}")
                if os.path.exists(output_path):
                    os.unlink(output_path)
                    logger.info(f"清理输出文件: {output_path}")
            except Exception as e:
                logger.error(f"清理临时文件时出错: {str(e)}")
        
    except Exception as e:
        error_msg = f"处理视频时出错: {str(e)}"
        logger.error(error_msg)
        logger.error(traceback.format_exc())
        return jsonify({'error': error_msg}), 500

@app.route('/trim-video', methods=['POST'])
def trim_video():
    input_path = None
    output_path = None
    try:
        # 获取上传的视频文件
        video_file = request.files['video']
        if not video_file:
            raise ValueError("No video file uploaded")

        # 获取开始和结束时间
        start_time = float(request.form['start_time'])
        end_time = float(request.form['end_time'])

        logger.info(f"Processing video with trim parameters: start={start_time}, end={end_time}")

        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as temp_input:
            video_file.save(temp_input.name)
            input_path = temp_input.name
            logger.info(f"Saved input video to: {input_path}")

        # 创建输出临时文件
        output_path = tempfile.mktemp(suffix='.mp4')
        logger.info(f"Output path: {output_path}")

        # 构建FFmpeg命令
        command = [
            FFMPEG_PATH,
            '-i', input_path,
            '-ss', str(start_time),
            '-to', str(end_time),
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',
            '-c:a', 'aac',
            '-b:a', '128k',
            output_path
        ]

        logger.info(f"Executing FFmpeg command: {' '.join(command)}")

        # 执行FFmpeg命令
        result = subprocess.run(command, capture_output=True, text=True)
        
        if result.returncode != 0:
            error_msg = f"FFmpeg error: {result.stderr}"
            logger.error(error_msg)
            return jsonify({
                'error': error_msg,
                'details': result.stderr
            }), 500

        # 检查输出文件是否存在
        if not os.path.exists(output_path):
            error_msg = "Output file was not created"
            logger.error(error_msg)
            return jsonify({'error': error_msg}), 500

        # 发送处理后的文件
        return send_file(
            output_path,
            mimetype='video/mp4',
            as_attachment=True,
            download_name='trimmed-video.mp4'
        )

    except Exception as e:
        error_msg = f"Error processing video: {str(e)}"
        logger.error(error_msg)
        logger.error(traceback.format_exc())
        return jsonify({
            'error': error_msg,
            'traceback': traceback.format_exc()
        }), 500

    finally:
        # 清理临时文件
        try:
            if input_path and os.path.exists(input_path):
                os.unlink(input_path)
                logger.info(f"Cleaned up input file: {input_path}")
            if output_path and os.path.exists(output_path):
                os.unlink(output_path)
                logger.info(f"Cleaned up output file: {output_path}")
        except Exception as e:
            logger.error(f"Error cleaning up temporary files: {str(e)}")

@app.route('/get-video-info', methods=['POST'])
def get_video_info():
    """通过FFprobe获取视频信息"""
    input_path = None
    
    try:
        # 检查是否有文件上传
        if 'video' not in request.files:
            return jsonify({'error': '没有上传视频文件'}), 400
        
        video_file = request.files['video']
        if video_file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        # 检查FFprobe是否可用
        if not FFPROBE_PATH:
            return jsonify({'error': 'FFprobe不可用，无法获取视频信息'}), 500
        
        logger.info(f"获取视频信息: {video_file.filename}")
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='', delete=False) as temp_input:
            video_file.save(temp_input.name)
            input_path = temp_input.name
            logger.info(f"保存视频文件到: {input_path}")
        
        # 使用FFprobe获取视频信息（JSON格式）
        command = [
            FFPROBE_PATH,
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            input_path
        ]
        
        logger.info(f"执行FFprobe命令: {' '.join(command)}")
        
        # 执行FFprobe命令
        result = subprocess.run(command, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"FFprobe错误: {result.stderr}")
        
        # 解析JSON输出
        try:
            probe_data = json.loads(result.stdout)
        except json.JSONDecodeError as e:
            raise Exception(f"无法解析FFprobe输出: {str(e)}")
        
        # 提取视频流信息
        video_stream = None
        audio_stream = None
        
        if 'streams' in probe_data:
            for stream in probe_data['streams']:
                if stream.get('codec_type') == 'video' and video_stream is None:
                    video_stream = stream
                elif stream.get('codec_type') == 'audio' and audio_stream is None:
                    audio_stream = stream
        
        # 提取格式信息
        format_info = probe_data.get('format', {})
        
        # 构建返回信息
        video_info = {
            'width': 0,
            'height': 0,
            'duration': 0,
            'fps': 0,
            'codec': '',
            'bitrate': 0,
            'size': 0,
            'has_audio': audio_stream is not None
        }
        
        if video_stream:
            video_info['width'] = int(video_stream.get('width', 0))
            video_info['height'] = int(video_stream.get('height', 0))
            video_info['codec'] = video_stream.get('codec_name', '')
            video_info['codec_long_name'] = video_stream.get('codec_long_name', '')
            
            # 获取帧率
            fps_str = video_stream.get('r_frame_rate', '0/1')
            if '/' in fps_str:
                num, den = map(int, fps_str.split('/'))
                video_info['fps'] = num / den if den > 0 else 0
            else:
                video_info['fps'] = float(fps_str) if fps_str else 0
        
        if format_info:
            duration_str = format_info.get('duration', '0')
            video_info['duration'] = float(duration_str) if duration_str else 0
            
            bitrate_str = format_info.get('bit_rate', '0')
            video_info['bitrate'] = int(bitrate_str) if bitrate_str else 0
            
            size_str = format_info.get('size', '0')
            video_info['size'] = int(size_str) if size_str else 0
        
        logger.info(f"视频信息: {video_info}")
        
        return jsonify({
            'success': True,
            'info': video_info,
            'message': '视频信息获取成功'
        })
        
    except Exception as e:
        error_msg = f"获取视频信息时出错: {str(e)}"
        logger.error(error_msg)
        logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500
    
    finally:
        # 清理临时文件
        try:
            if input_path and os.path.exists(input_path):
                os.unlink(input_path)
                logger.info(f"清理临时文件: {input_path}")
        except Exception as e:
            logger.error(f"清理临时文件时出错: {str(e)}")

@app.route('/api/exercises')
def get_exercises():
    """获取所有手指操列表"""
    exercises = get_exercise_folders()
    return jsonify(exercises)

@app.route('/api/exercises/<int:exercise_id>/videos')
def get_exercise_videos(exercise_id):
    """获取指定手指操的视频列表"""
    folder_name = f'shouzhicao_{exercise_id}'
    videos = get_videos_in_folder(folder_name)
    return jsonify(videos)

@app.route('/api/evaluate_finger_exercise', methods=['POST', 'OPTIONS'])
def evaluate_finger_exercise():
    """评估手指操练习"""
    logger.info("收到手指操评估请求")
    
    # 处理预检请求
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        # 获取上传的文件
        if 'file' not in request.files:
            return jsonify({
                'status': 0,
                'message': '没有上传文件'
            }), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({
                'status': 0,
                'message': '没有选择文件'
            }), 400
        
        # 获取表单参数
        exercise_id = request.form.get('exercise_id', '')
        episode_id = request.form.get('episode_id', '')
        timestamp = request.form.get('timestamp', '')
        duration = request.form.get('duration', '')
        is_streaming = request.form.get('is_streaming', 'false')
        
        logger.info(f"参数: exercise_id={exercise_id}, episode_id={episode_id}, duration={duration}")
        logger.info(f"文件: {file.filename}, 大小: {file.content_length}")
        
        # 模拟评估逻辑（这里可以替换为实际的AI评估算法）
        import random
        score = random.randint(70, 95)  # 模拟得分
        
        # 返回评估结果
        result = {
            'status': 1,
            'message': '评估成功',
            'data': {
                'score': score,
                'exercise_id': exercise_id,
                'episode_id': episode_id,
                'feedback': '手指动作标准度较好，建议继续保持',
                'suggestions': [
                    '手指伸展幅度可以再大一些',
                    '动作节奏保持得很好',
                    '建议增加练习频率'
                ]
            }
        }
        
        logger.info(f"评估结果: 得分={score}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"评估手指操时出错: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({
            'status': 0,
            'message': f'评估失败: {str(e)}'
        }), 500

@app.route('/extract-frames', methods=['POST'])
def extract_frames():
    """提取视频帧序列"""
    input_path = None
    output_dir = None
    zip_path = None
    
    try:
        # 检查是否有文件上传
        if 'video' not in request.files:
            return jsonify({'error': '没有上传视频文件'}), 400
        
        video_file = request.files['video']
        if video_file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        # 获取参数
        frame_rate = float(request.form.get('frame_rate', 1.0))
        frame_prefix = request.form.get('frame_prefix', 'frame')
        start_time = float(request.form.get('start_time', 0))
        end_time = float(request.form.get('end_time', 10))
        
        logger.info(f"提取帧请求: frame_rate={frame_rate}, prefix={frame_prefix}, time={start_time}-{end_time}")
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as temp_input:
            video_file.save(temp_input.name)
            input_path = temp_input.name
            logger.info(f"保存输入视频到: {input_path}")
        
        # 创建输出目录
        output_dir = tempfile.mkdtemp()
        logger.info(f"输出目录: {output_dir}")
        
        # 构建FFmpeg命令提取帧
        # 计算帧间隔
        frame_interval = 1.0 / frame_rate
        
        command = [
            FFMPEG_PATH,
            '-i', input_path,
            '-ss', str(start_time),
            '-to', str(end_time),
            '-vf', f'fps={frame_rate}',
            '-q:v', '2',  # 高质量
            os.path.join(output_dir, f'{frame_prefix}_%03d.png')
        ]
        
        logger.info(f"执行FFmpeg命令: {' '.join(command)}")
        
        # 执行FFmpeg命令
        result = subprocess.run(command, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"FFmpeg错误: {result.stderr}")
        
        # 检查是否有帧文件生成
        frame_files = [f for f in os.listdir(output_dir) if f.endswith('.png')]
        if not frame_files:
            raise Exception("没有生成任何帧文件")
        
        logger.info(f"生成了 {len(frame_files)} 个帧文件")
        
        # 创建ZIP文件
        zip_path = tempfile.mktemp(suffix='.zip')
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for frame_file in sorted(frame_files):
                file_path = os.path.join(output_dir, frame_file)
                zipf.write(file_path, frame_file)
        
        # 发送ZIP文件
        return send_file(
            zip_path,
            mimetype='application/zip',
            as_attachment=True,
            download_name='frames.zip'
        )
        
    except Exception as e:
        error_msg = f"提取帧时出错: {str(e)}"
        logger.error(error_msg)
        logger.error(traceback.format_exc())
        return jsonify({'error': error_msg}), 500
    
    finally:
        # 清理临时文件
        try:
            if input_path and os.path.exists(input_path):
                os.unlink(input_path)
                logger.info(f"清理输入文件: {input_path}")
            if output_dir and os.path.exists(output_dir):
                import shutil
                shutil.rmtree(output_dir)
                logger.info(f"清理输出目录: {output_dir}")
            if zip_path and os.path.exists(zip_path):
                os.unlink(zip_path)
                logger.info(f"清理ZIP文件: {zip_path}")
        except Exception as e:
            logger.error(f"清理临时文件时出错: {str(e)}")

@app.route('/circular-crop', methods=['POST'])
def circular_crop():
    """圆形裁切视频帧"""
    if not PIL_AVAILABLE:
        return jsonify({'error': 'PIL库未安装，无法进行圆形裁切。请安装Pillow库: pip install Pillow'}), 500
    
    input_path = None
    output_dir = None
    zip_path = None
    
    try:
        # 检查是否有文件上传
        if 'video' not in request.files:
            return jsonify({'error': '没有上传视频文件'}), 400
        
        video_file = request.files['video']
        if video_file.filename == '':
            return jsonify({'error': '没有选择文件'}), 400
        
        # 获取参数
        frame_rate = float(request.form.get('frame_rate', 1.0))
        frame_prefix = request.form.get('frame_prefix', 'frame')
        start_time = float(request.form.get('start_time', 0))
        end_time = float(request.form.get('end_time', 10))
        crop_x = int(request.form.get('crop_x', 0))
        crop_y = int(request.form.get('crop_y', 0))
        crop_size = int(request.form.get('crop_size', 200))
        output_size = int(request.form.get('output_size', 200))
        
        logger.info(f"圆形裁切请求: crop=({crop_x},{crop_y},{crop_size}), output={output_size}")
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as temp_input:
            video_file.save(temp_input.name)
            input_path = temp_input.name
            logger.info(f"保存输入视频到: {input_path}")
        
        # 创建输出目录
        output_dir = tempfile.mkdtemp()
        logger.info(f"输出目录: {output_dir}")
        
        # 构建FFmpeg命令提取帧
        command = [
            FFMPEG_PATH,
            '-i', input_path,
            '-ss', str(start_time),
            '-to', str(end_time),
            '-vf', f'fps={frame_rate}',
            '-q:v', '2',  # 高质量
            os.path.join(output_dir, f'{frame_prefix}_%03d.png')
        ]
        
        logger.info(f"执行FFmpeg命令: {' '.join(command)}")
        
        # 执行FFmpeg命令
        result = subprocess.run(command, capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"FFmpeg错误: {result.stderr}")
        
        # 检查是否有帧文件生成
        frame_files = [f for f in os.listdir(output_dir) if f.endswith('.png')]
        if not frame_files:
            raise Exception("没有生成任何帧文件")
        
        logger.info(f"生成了 {len(frame_files)} 个帧文件，开始圆形裁切处理")
        
        # 对每个帧进行圆形裁切
        processed_files = []
        for i, frame_file in enumerate(sorted(frame_files)):
            try:
                # 打开原始图片
                original_path = os.path.join(output_dir, frame_file)
                
                # 检查原始文件是否存在
                if not os.path.exists(original_path):
                    logger.error(f"原始帧文件不存在: {original_path}")
                    continue
                
                with Image.open(original_path) as img:
                    # 裁切指定区域
                    crop_box = (crop_x, crop_y, crop_x + crop_size, crop_y + crop_size)
                    cropped = img.crop(crop_box)
                    
                    # 调整到输出尺寸
                    if cropped.size != (output_size, output_size):
                        cropped = cropped.resize((output_size, output_size), Image.Resampling.LANCZOS)
                    
                    # 创建圆形遮罩
                    mask = Image.new('L', (output_size, output_size), 0)
                    draw = ImageDraw.Draw(mask)
                    draw.ellipse((0, 0, output_size, output_size), fill=255)
                    
                    # 应用圆形遮罩，确保圆角外完全透明
                    result_img = Image.new('RGBA', (output_size, output_size), (0, 0, 0, 0))
                    result_img.paste(cropped, (0, 0))
                    result_img.putalpha(mask)
                    
                    # 确保圆形区域外的像素完全透明
                    result_img = result_img.convert('RGBA')
                    data = result_img.getdata()
                    new_data = []
                    for item in data:
                        # 如果alpha通道为0，确保RGB也为0
                        if item[3] == 0:
                            new_data.append((0, 0, 0, 0))
                        else:
                            new_data.append(item)
                    result_img.putdata(new_data)
                    
                    # 保存处理后的图片（保持原始文件名）
                    processed_path = os.path.join(output_dir, frame_file)
                    result_img.save(processed_path, 'PNG')
                    processed_files.append(frame_file)
                
                logger.info(f"处理完成 {i+1}/{len(frame_files)}: {frame_file}")
                
            except Exception as e:
                logger.error(f"处理帧 {frame_file} 时出错: {str(e)}")
                continue
        
        if not processed_files:
            raise Exception("没有成功处理任何帧文件")
        
        logger.info(f"成功处理了 {len(processed_files)} 个帧文件")
        
        # 创建ZIP文件
        zip_path = tempfile.mktemp(suffix='.zip')
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for processed_file in processed_files:
                file_path = os.path.join(output_dir, processed_file)
                zipf.write(file_path, processed_file)
        
        # 发送ZIP文件
        return send_file(
            zip_path,
            mimetype='application/zip',
            as_attachment=True,
            download_name='circular_frames.zip'
        )
        
    except Exception as e:
        error_msg = f"圆形裁切时出错: {str(e)}"
        logger.error(error_msg)
        logger.error(traceback.format_exc())
        return jsonify({'error': error_msg}), 500
    
    finally:
        # 清理临时文件
        try:
            if input_path and os.path.exists(input_path):
                os.unlink(input_path)
                logger.info(f"清理输入文件: {input_path}")
            if output_dir and os.path.exists(output_dir):
                import shutil
                shutil.rmtree(output_dir)
                logger.info(f"清理输出目录: {output_dir}")
            if zip_path and os.path.exists(zip_path):
                os.unlink(zip_path)
                logger.info(f"清理ZIP文件: {zip_path}")
        except Exception as e:
            logger.error(f"清理临时文件时出错: {str(e)}")

if __name__ == '__main__':
    app.run(debug=True) 