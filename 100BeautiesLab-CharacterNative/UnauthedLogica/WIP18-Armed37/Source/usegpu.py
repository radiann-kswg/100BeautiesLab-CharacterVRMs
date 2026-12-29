import bpy                                           # 描画を GPU（OPTIX）だけで行う。--factory-startup では設定が空で、CPU に落ちるため毎回入れる
def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    assert any(d.use for d in p.devices), "OPTIX の GPU が見つからない"
    s = bpy.context.scene; s.cycles.device = "GPU"; s.cycles.denoiser = "OPTIX"; s.cycles.denoising_use_gpu = True
