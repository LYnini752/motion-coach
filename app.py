import os
import json
from pathlib import Path

os.environ.setdefault('GRADIO_ANALYTICS_ENABLED', 'False')
import gradio as gr
from analysis import analyze_video, preview_region


CSS = Path(__file__).with_name('studio.css').read_text(encoding='utf-8')
VIEWER_JS = Path(__file__).with_name('viewer.js').read_text(encoding='utf-8')
EMPTY_SUMMARY = '### 等待一次新的观察\n上传录像并开始分析后，这里会显示检测覆盖率、关节角度和回看提示。'
EMPTY_ORIGIN = '当前为原片预览 · 点击“一键看效果”查看内置示例的真实预计算结果。'


def result_cards(report=None):
    if report is None:
        values = [('—', '片段时长'), ('—', '可用采样帧'), ('—', '检测覆盖率'), ('—', '候选关键帧')]
    else:
        values = [(f"{report['processed_seconds']:g}s", '片段时长'),
                  (f"{report['usable_frames']} / {report['sampled_frames']}", '可用采样帧'),
                  (f"{report['coverage']:.0%}", '检测覆盖率'),
                  (str(len(report['keyframes'])), '候选关键帧')]
    return '<div class="mc-stats">' + ''.join(
        f'<div><strong>{value}</strong><span>{label}</span></div>' for value, label in values
    ) + '</div><p class="mc-stats-note">覆盖率表示有可用关节的采样帧比例，不代表动作评分或所有关节的准确率。</p>'


def run(video, threshold, sport, side, view, fps, crop_left=0, crop_top=0, crop_width=100, crop_height=100, progress=gr.Progress()):
    try:
        return analyze_video(video, threshold, sport, side, view, int(fps), progress,
                             crop=(crop_left, crop_top, crop_width, crop_height))
    except Exception as exc:
        raise gr.Error(str(exc)) from None


def run_studio(*args, progress=gr.Progress()):
    result = run(*args, progress=progress)
    return (*result, gr.Tabs(selected='compare'), args[0], result[0], result_cards(result[4]),
            '本次分析结果 · 来自当前输入片段。对照画面按视频播放时间同步；裁剪后视野可能不同。')


def preview(video, left, top, width, height):
    try:
        return preview_region(video, left, top, width, height)
    except Exception as exc:
        raise gr.Error(str(exc)) from None


def reset_clip(video):
    return (video, None, None, [], EMPTY_SUMMARY, None, None, None, gr.Tabs(selected='source'),
            None, None, result_cards(), '当前片段尚未分析 · 上一次结果已清空。')


def load_sample():
    return (str(Path(__file__).parent / 'examples/golf-demo.mp4'), 'golf', 'right', 'side', 15, .65, 0, 0, 100, 100)


def view_sample():
    folder = Path(__file__).parent / 'examples/result'
    report = json.loads((folder / 'report.json').read_text(encoding='utf-8'))
    gallery = [(str(folder / name), caption) for name, caption in json.loads((folder / 'gallery.json').read_text(encoding='utf-8'))]
    return (str(folder / 'skeleton.mp4'), str(folder / 'motion.png'), gallery,
            (folder / 'summary.md').read_text(encoding='utf-8'), report,
            [str(folder / n) for n in ['measurements.csv', 'report.json', 'summary.md']],
            gr.Tabs(selected='analysis'))


def open_demo():
    inputs = load_sample()
    result = view_sample()[:6]
    return (*inputs, inputs[0], *result, None, gr.Tabs(selected='compare'),
            inputs[0], result[0], result_cards(result[4]),
            '内置高清示例 · 真实预计算结果，未重新运行模型。原片与骨架来自同一段 16 秒慢动作；不是你上传视频的分析结果。')


def reload_sample():
    inputs = load_sample()
    return (*inputs, *reset_clip(inputs[0]))


def build_app():
    sample_path = load_sample()[0]
    theme = gr.themes.Base(primary_hue='lime', neutral_hue='zinc', font=['Inter', 'PingFang SC', 'system-ui', 'sans-serif']).set(
        body_background_fill='#080b09', body_background_fill_dark='#080b09',
        body_text_color='#edf3e9', body_text_color_dark='#edf3e9',
        block_background_fill='#111610', block_background_fill_dark='#111610',
        block_border_color='#2a3428', block_border_color_dark='#2a3428',
        block_label_text_color='#b3c0ab', block_label_text_color_dark='#b3c0ab',
        block_label_background_fill='#111610', block_label_background_fill_dark='#111610',
        block_title_text_color='#edf3e9', block_title_text_color_dark='#edf3e9',
        input_background_fill='#0b100b', input_background_fill_dark='#0b100b',
        input_border_color='#34402f', input_border_color_dark='#34402f',
        input_placeholder_color='#83917c', input_placeholder_color_dark='#83917c',
        button_primary_background_fill='#c2ff46', button_primary_background_fill_dark='#c2ff46',
        button_primary_background_fill_hover='#d4ff82', button_primary_background_fill_hover_dark='#d4ff82',
        button_primary_text_color='#101707', button_primary_text_color_dark='#101707',
        button_secondary_background_fill='#1b2417', button_secondary_background_fill_dark='#1b2417',
        button_secondary_text_color='#edf3e9', button_secondary_text_color_dark='#edf3e9',
        border_color_primary='#2a3428', border_color_primary_dark='#2a3428',
    )
    with gr.Blocks(title='Motion Coach · 运动姿态观察室', theme=theme, css=CSS, js=VIEWER_JS, analytics_enabled=False) as demo:
        gr.HTML('''<header class="mc-nav"><div class="mc-brand"><span class="mc-mark">M<span>↗</span></span><span>MOTION<span class="mc-brand-light"> / COACH</span></span></div><div class="mc-mode"><i></i> 本机分析 <span class="mc-divider">/</span> 2D OBSERVER</div></header>
        <section class="mc-hero"><div><div class="mc-eyebrow">MOVE. REPLAY. UNDERSTAND.</div><h1>每一个动作，<br><span>都值得看清。</span></h1><p>让原片与骨架并排回放，找到值得再看一遍的瞬间。</p></div><div class="mc-hero-side"><span class="mc-orbit">↗</span><span>网球 / 高尔夫 / 滑雪<br><b>YOUR MOVEMENT, IN FOCUS.</b></span></div></section>''')
        with gr.Row(elem_id='mc-demo-strip'):
            gr.HTML('<div class="mc-demo-copy"><span class="mc-tag">READY TO PLAY</span><h2>先看一次完整效果</h2><p>1080p 高尔夫原片 + 真实骨架 + 关键帧。无需上传、无需下载模型。</p></div>')
            hero_demo = gr.Button('一键看效果  ↗', variant='primary', elem_id='mc-demo', scale=0, min_width=220)
        with gr.Row(equal_height=False, elem_id='mc-workspace'):
            with gr.Column(scale=3, min_width=300, elem_id='mc-controls'):
                gr.HTML('<div class="mc-section"><span>01 / SETUP</span><h2>准备你的片段</h2></div>')
                sport = gr.Radio([('网球', 'tennis'), ('高尔夫', 'golf'), ('滑雪', 'skiing')], value='golf', label='选择运动', elem_id='mc-sport')
                video = gr.File(value=sample_path, type='filepath', file_types=['video'], label='上传录像', elem_id='mc-upload')
                gr.Markdown('单人 · 固定机位 · 全身入镜  \n最多分析前 60 秒，文件不超过 500 MB。', elem_classes=['mc-hint'])
                gr.Markdown('内置 **1080p 高清高尔夫示例**。顶部“一键看效果”立即展示完整结果；上传自己的录像后，点“分析当前片段”。')
                sample_load = gr.Button('重新载入高清挥杆示例', size='sm')
                gr.Markdown('[Hut2026 / CC0](https://commons.wikimedia.org/wiki/File:Suvichaya_Vinijchaitham_Golf_Swing_Slow_Mo_2026.webm) · 16 秒完整近景慢动作，仅用于试用。', elem_classes=['mc-hint'])
                side = gr.Radio([('右侧', 'right'), ('左侧', 'left')], value='right', label='惯用侧 · 网球 / 高尔夫')
                with gr.Accordion('拍摄与分析设置', open=False):
                    view = gr.Radio([('正面 / 背面', 'front'), ('侧面', 'side'), ('不确定', 'unknown')], value='side', label='拍摄方向', info='只记录方向，不自动校正透视。')
                    threshold = gr.Slider(.3, .95, value=.65, step=.05, label='关键点置信度')
                    fps = gr.Radio([10, 15, 30], value=15, label='分析帧率', info='快速挥拍可选 30，处理耗时更长。')
                    gr.Markdown('**人物区域** · 默认使用完整画面。裁剪时请确保整个动作都在框内。')
                    with gr.Row():
                        crop_left = gr.Number(value=0, minimum=0, maximum=95, label='左边起点 %')
                        crop_top = gr.Number(value=0, minimum=0, maximum=95, label='上边起点 %')
                    with gr.Row():
                        crop_width = gr.Number(value=100, minimum=5, maximum=100, label='区域宽度 %')
                        crop_height = gr.Number(value=100, minimum=5, maximum=100, label='区域高度 %')
                    preview_button = gr.Button('预览人物区域', size='sm')
                    preview_image = gr.Image(label='首帧裁剪预览', interactive=False)
                    preview_button.click(preview, [video, crop_left, crop_top, crop_width, crop_height], preview_image)
                button = gr.Button('分析当前片段  ↗', variant='primary', elem_id='mc-start')
                gr.Markdown('首次分析需下载姿态模型。分析过程中请保持页面打开。', elem_classes=['mc-hint'])
            with gr.Column(scale=7, min_width=360, elem_id='mc-stage'):
                gr.HTML('<div class="mc-section mc-stage-heading"><div><span>02 / REPLAY</span><h2>你的动作，逐帧看清</h2></div><span class="mc-tag">VIDEO WORKSPACE</span></div>')
                origin = gr.Markdown(EMPTY_ORIGIN, elem_id='mc-origin')
                with gr.Tabs(selected='source', elem_id='mc-viewer') as viewer:
                    with gr.Tab('并排对照', id='compare'):
                        with gr.Row(elem_id='mc-compare'):
                            compare_source = gr.Video(label='原片 · 主控播放', interactive=False, height=510, elem_id='mc-compare-source')
                            compare_output = gr.Video(label='骨架 · 跟随原片', interactive=False, height=510, elem_id='mc-compare-output')
                        with gr.Row(elem_id='mc-playback'):
                            play = gr.Button('播放 / 暂停', size='sm')
                            restart = gr.Button('从头回放', size='sm')
                            speed = gr.Radio([('0.25×', .25), ('0.5×', .5), ('1×', 1)], value=1, label='回放速度')
                        gr.Markdown('使用左侧原片的进度条定位，两侧同步。1× 为素材播放速度，示例本身已是慢动作。', elem_classes=['mc-hint'])
                    with gr.Tab('原始录像', id='source'):
                        source = gr.Video(value=sample_path, label='原始录像', interactive=False, height=510, elem_id='mc-source')
                    with gr.Tab('骨架回放', id='analysis'):
                        output = gr.Video(label='分析后显示骨架视频 · 无音轨', interactive=False, height=510)
                with gr.Accordion('额外观看 · YouTube 来源赛事影像选段', open=False):
                    gr.Video(value=str(Path(__file__).parent / 'examples/golf-event.mp4'), label='Dustin Johnson · FOX Sports · 720p', interactive=False)
                    gr.Markdown('赛事宣传片选段，包含切镜头，不作为默认分析输入。[FOX Sports / CC BY 3.0](https://commons.wikimedia.org/wiki/File:History_Awaits_Dustin_Johnson_at_The_U.S._Open.webm) · 截取原片 1.7–5.7 秒并移除音轨。')
                gr.HTML('<div class="mc-caption"><span class="mc-line"></span> 单人姿态追踪 <span>二维关节角度 / 动作变化 / 关键帧</span></div>')
        gr.HTML('<div class="mc-section mc-results-heading"><span>03 / INSIGHTS</span><h2>从回放到观察</h2><p>先看检测质量，再看角度和变化。缺失的关键点不会被当成有效测量。</p></div>')
        cards = gr.HTML(result_cards())
        with gr.Tabs(elem_id='mc-insights'):
            with gr.Tab('观察摘要'):
                summary = gr.Markdown(EMPTY_SUMMARY, elem_id='mc-summary')
            with gr.Tab('角度与变化'):
                chart = gr.Image(label='分析后显示角度与动作变化曲线', interactive=False)
            with gr.Tab('关键帧'):
                gallery = gr.Gallery(label='关键帧候选 · 请结合原片回看', columns=3, object_fit='contain')
            with gr.Tab('导出记录'):
                files = gr.File(file_count='multiple', label='下载数据与摘要', interactive=False)
                with gr.Accordion('完整测量记录', open=False):
                    report = gr.JSON(label='报告')
        gr.HTML('<footer class="mc-footer"><strong>观察动作，不替代教练。</strong><p>画面投影不等于真实力量、承重或伤病风险。请确认画面实际只有一人，模型可能漏检旁人。姿态在本机处理；依赖联网行为与数据保存说明见 README。</p><span>MOTION / COACH <b>SOFTWARE ALPHA · 2D</b></span></footer>')
        outputs = [output, chart, gallery, summary, report, files]
        controls = [video, sport, side, view, fps, threshold, crop_left, crop_top, crop_width, crop_height]
        result_outputs = [source, *outputs, preview_image, viewer, compare_source, compare_output, cards, origin]
        sample_load.click(reload_sample, outputs=[*controls, *result_outputs], api_name='load_sample')
        hero_demo.click(open_demo, outputs=[*controls, *result_outputs], api_name='view_sample')
        video.upload(reset_clip, video, result_outputs, queue=False)
        video.clear(reset_clip, video, result_outputs, queue=False)
        locked = [*controls, button, hero_demo, sample_load, preview_button]

        def begin_analysis(clip):
            cleared = list(reset_clip(clip))
            cleared[-1] = '正在分析当前片段 · 完成后自动打开并排对照。'
            return (*cleared, *(gr.update(interactive=False) for _ in locked))

        job = button.click(begin_analysis, video, [*result_outputs, *locked], queue=False).then(
            run_studio, [video, threshold, sport, side, view, fps, crop_left, crop_top, crop_width, crop_height],
            [*outputs, viewer, compare_source, compare_output, cards, origin], concurrency_limit=1,
            api_name='analyze_current')
        job.then(lambda: [gr.update(interactive=True) for _ in locked], outputs=locked, queue=False)
        job.failure(lambda: '分析未完成 · 请查看错误提示，调整片段或设置后重试。', outputs=origin, queue=False)
        play.click(None, js="() => window.motionCoachPlayback?.toggle()")
        restart.click(None, js="() => window.motionCoachPlayback?.restart()")
        speed.change(None, inputs=speed, js="(rate) => window.motionCoachPlayback?.rate(rate)")
    return demo


if __name__ == '__main__':
    build_app().queue(max_size=4).launch(server_name='127.0.0.1', server_port=int(os.getenv('PORT', '7864')), share=False, max_file_size='500mb')
