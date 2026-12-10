| variant                         |   week2_phishing_recall mean |   week2_phishing_recall std |   old_test_macro_F1 mean |   old_test_macro_F1 std |   new_weight | teacher                   |
|:--------------------------------|-----------------------------:|----------------------------:|-------------------------:|------------------------:|-------------:|:--------------------------|
| before retrain                  |                        0.187 |                       0.068 |                    0.816 |                   0     |            1 | claude-haiku-5-5 few_shot |
| retrained, 0% teacher mistakes  |                        0.574 |                       0.071 |                    0.815 |                   0.003 |            1 | claude-haiku-5-5 few_shot |
| retrained, 25% teacher mistakes |                        0.378 |                       0.079 |                    0.814 |                   0.003 |            1 | claude-haiku-5-5 few_shot |
| retrained, 50% teacher mistakes |                        0.248 |                       0.059 |                    0.812 |                   0.004 |            1 | claude-haiku-5-5 few_shot |
| retrained, 0% teacher mistakes  |                        0.865 |                       0.032 |                    0.813 |                   0.001 |           10 | claude-haiku-5-5 few_shot |
| retrained, 25% teacher mistakes |                        0.648 |                       0.099 |                    0.81  |                   0.003 |           10 | claude-haiku-5-5 few_shot |
| retrained, 50% teacher mistakes |                        0.4   |                       0.105 |                    0.81  |                   0.005 |           10 | claude-haiku-5-5 few_shot |
