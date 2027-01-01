"""What each results chart is for, how to read it and what our model shows.

The "shows" texts describe the model in this repository (results/metrics.json).
Values at 0.50 confidence are read from the curves. If you train again, check every
"shows" text against the new charts.
"""

CHARTS = [
    {"file": "confusion_matrix_normalized.png", "name": "Confusion matrix, normalised",
     "asks": "Does it mix up fire and smoke?",
     "purpose": ("Shows which class the model picks for each real object, as a share of that "
                 "class."),
     "reading": ("Each column is the real class and each row is the prediction. A dark "
                 "diagonal from top left is good."),
     "shows": ("Only 1% of smoke is called fire, and 1% of fire is called smoke, so the two "
               "are rarely mixed up. Do not quote 0.95 and 0.93 as accuracy: they match the "
               "recall curve at almost zero confidence. The 0.39 and 0.61 only show how false "
               "boxes split between smoke and fire.")},
    {"file": "confusion_matrix.png", "name": "Confusion matrix, counts",
     "asks": "How many boxes were right or wrong?",
     "purpose": ("The same matrix in numbers of boxes instead of shares."),
     "reading": ("The bottom row is missed objects. The right column is false boxes drawn "
                 "where there was nothing."),
     "shows": ("The 57,049 false boxes look alarming, but the counts match the curves at "
               "almost zero confidence, so nearly every weak guess is included. That is also "
               "why only 177 of 2,875 fires count as missed. At the app threshold of 0.50, "
               "there are far fewer false boxes and more misses.")},
    {"file": "BoxPR_curve.png", "name": "Precision-recall curve",
     "asks": "How good is it overall?",
     "purpose": ("Shows the trade-off between finding every fire and avoiding false boxes. "
                 "The area under the curve is the mAP@50 score."),
     "reading": ("The closer a curve stays to the top right corner, the better."),
     "shows": ("Smoke scores 0.835 and fire 0.717, or 0.776 together. Past about 80% recall, "
               "precision drops quickly, so finding the last few fires would cost many false "
               "alarms.")},
    {"file": "BoxF1_curve.png", "name": "F1 curve",
     "asks": "Which threshold is best balanced?",
     "purpose": ("F1 combines precision and recall in one score. The chart helps to choose a "
                 "confidence threshold."),
     "reading": ("The peak of the thick line is the best balance between missed fires and "
                 "false boxes."),
     "shows": ("The peak is 0.75 at a confidence of 0.325. The app alerts at 0.50, where F1 "
               "is about 0.71. That choice is stricter: fewer false alarms, but more misses.")},
    {"file": "BoxP_curve.png", "name": "Precision curve",
     "asks": "Can we trust a detection?",
     "purpose": ("Precision is the share of detections that are correct. The chart shows how "
                 "it changes with confidence."),
     "reading": ("Higher is better. The line should rise as the model becomes more confident."),
     "shows": ("At the app threshold of 0.50, about 87% of detections are correct: roughly "
               "90% for smoke and 85% for fire.")},
    {"file": "BoxR_curve.png", "name": "Recall curve",
     "asks": "How many fires does it miss?",
     "purpose": ("Recall is the share of real fire and smoke that the model finds. The chart "
                 "shows how it changes with confidence."),
     "reading": ("Higher is better. The line always falls as the threshold gets stricter."),
     "shows": ("At the app threshold of 0.50, it finds about 60% in a single image: roughly "
               "69% of smoke and 50% of fire. A lower threshold finds more, with more false "
               "alarms.")},
    {"file": "results.png", "name": "Training history",
     "asks": "Did it train properly?",
     "purpose": ("Shows how the model improved over 50 rounds of training, called epochs."),
     "reading": ("The six loss charts on the left should fall. The four score charts on the "
                 "right, measured on separate validation images, should rise and then level "
                 "off."),
     "shows": ("Scores level off after about epoch 35, so 50 epochs were enough. Validation "
               "box loss stops falling near epoch 40 while training loss keeps falling, an "
               "early sign of overfitting. More varied fire images should help more than "
               "longer training.")},
]
