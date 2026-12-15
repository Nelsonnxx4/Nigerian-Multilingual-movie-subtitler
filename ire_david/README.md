# Ire David

**Role:** Subgroup B (translation)

Translation with N-ATLaS (4-bit GGUF) using llama-cpp-python on a Colab T4. Tested batch sizes 5, 10 and 15 and kept 5.

## Files

- `translate.py` - translation module used by the app (latest version with the untranslated-line retries and repeat penalty)
- `notebooks/` - run_translation and the step 8 notebook
- `logs/` - translation outputs; files ending _FIXED are from the latest version
- `logs/step8/` - step 8 run, timing chart and batch log
- `logs/batch_size_test/` - outputs for batch sizes 5, 10 and 15

## Place in the app

processing/subgroup_b/translate.py. The model file N-ATLaS.Q4_K_M.gguf (about 5 GB) is not included, it goes in SubgroupB/models/
