class_name ScoreComponent
extends Control

@onready var score_label: Label = $ScoreLabel

func _ready() -> void:
	update_score(0)

func update_score(amount: int) -> void:
	score_label.text = "Score: %d" % [amount]
