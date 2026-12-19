# W.R.A.I.T.H. 1.7.1 beta — voice engine update

This is an incremental update of 1.7.0 beta, with the existing Star Citizen 5.0 SDK, controls, telemetry, memory and appearance retained. It is a Windows source distribution, **not** a precompiled Windows executable.

## Install / upgrade

1. Close W.R.A.I.T.H. Extract this ZIP to a fresh folder.
2. Install 64-bit Python 3.11 if needed. Run `Install.bat` from the extracted folder with internet access to install dependencies and speech models. The initial Kokoro model download is several hundred MB. Piper and Kokoro setup failures are reported; either can be retried.
3. Run `Launch.bat`. In Settings > Audio, choose a voice engine, choose a Kokoro speaker, and click Test voice.
4. Existing settings, local database, ChatGPT credentials and speech recognition models remain under %LOCALAPPDATA%\EPOXE AI (no deletion or reset).
5. Optional: run Build_EXE.bat on Windows for a self-contained application executable containing the Python runtime. Models remain external in LOCALAPPDATA. Build and launch of that EXE have not been tested in the Linux development environment.

## Voice profiles

- **Kokoro (default):** local CPU ONNX inference; speaker choices Onyx, Fenrir, Adam, George (default), Daniel and Lewis. The speaker setting applies only to Kokoro. Legacy Piper default preferences migrate once to Kokoro; Windows selection is preserved. Piper can be reselected.
- **Piper:** existing offline Alan voice; automatic fallback when Kokoro or Qwen cannot synthesize.
- **Windows SAPI:** final fallback or explicit selection; installed Windows voice, without PCM robotic effects.
- **Qwen3-TTS (experimental):** Run Install_Qwen.bat separately, then Launch.bat (not the bundled EXE). Uses the English Ryan speaker of the 1.7B CustomVoice model, with mood and pacing prompts. This is not a custom cloned voice. A compatible CUDA setup is recommended; CPU generation can be slow. Separate conversation and emergency synthesis lanes can load two model instances and use substantial memory. Do not depend on it for timely alerts until measured on your PC. It is deliberately excluded from the frozen EXE package.

Kokoro, Piper and Qwen pass through the same existing pitch, radio, ring modulation, undertone, combat, fault and volume effects. Bass resonance and pace controls are new. Critical warnings still disable pitch faults; synthesis is asynchronous relative to the UI but model generation is not guaranteed to be interruptible. The first utterance loads model weights and might take longer. Models are cached separately in the conversation and warning workers; each checks selection on its next utterance. A fallback is logged and the chosen setting is preserved. Failed synthesis can fall back before speech starts, but speech already started is not replayed. If the current selection is unavailable in only one worker, the warning and conversational voices can temporarily differ. No extra paid API or subscription is needed for any local voice.

## Verification

219 tests passed in this environment, including 7 new tests covering adapter calls, PCM conversion, cancellation, fallback, switching and settings migration. Three existing SDK modules could not import (missing grpc/protobuf). Tests mock backend models and audio devices. Actual model downloads, real synthesis, Windows sound playback, frozen executable and live Star Citizen were not verified here.

Upstream setup references:
- https://github.com/thewh1teagle/kokoro-onnx (model asset release model-files-v1.1)
- https://huggingface.co/hexgrad/Kokoro-82M (Apache-2.0 model)
- https://github.com/QwenLM/Qwen3-TTS (optional advanced backend)
- https://github.com/OHF-Voice/piper1-gpl (existing fallback; voice model terms apply)
