extends SceneTree
## The day and the weather: the clock runs at the set pace, it is light by day and dark at
## night, a storm builds and clears, lightning strikes with thunder to follow, the roofs keep
## the rain off, and the watch shows the time and the weather.
var failed := false

func _initialize():
    test.call_deferred()

func fail(message: String) -> void:
    failed = true
    push_error(message)

func check(ok: bool, good: String, bad: String) -> void:
    if ok:
        print("OK ", good)
    else:
        fail(bad)

func run(weather: Weather, seconds: float) -> void:
    var step := 1. / 72.
    for i in int(seconds / step):
        weather._process(step)

func test():
    var world = load("res://house.tscn").instantiate()
    root.add_child(world)
    world.get_node("Horde").process_mode = Node.PROCESS_MODE_DISABLED
    var player: CharacterBody3D = world.get_node("Walker")
    player.set_physics_process(false)
    var weather: Weather = world.get_node("Weather")
    weather.set_process(false)
    var rig = world.get_node("Walker/Origin/Hands")
    rig.prepare()
    for i in 5:
        await physics_frame

    check(is_equal_approx(weather.minutes, Weather.START), "the game starts at 16:00", "The game does not start at the set time")
    check(Weather.light_at(13. * 60.) == 1. and Weather.light_at(23. * 60.) == 0. and Weather.light_at(2. * 60.) == 0.,
        "it is light at 1 pm and dark at 11 pm and 2 am", "Day and night are at the wrong times")
    var dawn := Weather.light_at(6.25 * 60.)
    var dusk := Weather.light_at(18.75 * 60.)
    check(dawn > .2 and dawn < .8 and dusk > .2 and dusk < .8, "dawn and dusk fade gradually", "Dawn or dusk is not gradual")
    run(weather, 10.)
    check(absf(weather.minutes - Weather.START - 5.) < .05, "an hour of game time takes two real minutes", "The clock runs at the wrong pace: %s" % weather.minutes)

    # The first storm builds, rains, thunders, then clears.
    check(weather.storm == 0. and weather.kind() == Weather.OVERCAST, "it starts dry", "It is already raining at the start")
    weather.minutes = Weather.FIRST_STORM
    run(weather, Weather.BUILD * 1.05)
    check(weather.storm == 1. and weather.kind() == Weather.THUNDER_STORM and weather.rain_mesh.visible,
        "the first storm builds to full rain and thunder", "The storm did not build: %s" % weather.storm)
    check(weather.wet > .5, "the ground gets wet", "The ground is not wet in the rain")
    var flashed := false
    var rumbled := false
    for i in 60 * 72:
        weather._process(1. / 72.)
        flashed = flashed or weather._flash() > .1
        rumbled = rumbled or weather.rumbles.size() > 0
        if flashed and rumbled:
            break
    check(flashed and rumbled, "lightning strikes and thunder follows", "No lightning within a minute of a full storm")
    weather.minutes = weather.storm_until
    var next: float = 0.
    run(weather, Weather.BUILD * 1.05)
    next = weather.storm_due
    check(weather.storm == 0. and weather.kind() == Weather.OVERCAST and not weather.rain_mesh.visible,
        "the storm clears", "The storm did not clear: %s" % weather.storm)
    check(next > weather.minutes + 3. * 60. and weather.storm_until > next, "another storm is due hours later", "The next storm is planned wrongly")

    # The roofs keep the rain off the hall and the porch, not the lawn.
    check(weather.roof_over(Vector3(0., 1.6, 4.)) > 3., "the house roof covers the hall", "The hall is open to the rain")
    check(weather.roof_over(Vector3(0., 1., 11.5)) > 1.5, "the porch roof covers the front step", "The porch is open to the rain")
    check(weather.roof_over(Vector3(-6., 1., 26.)) < 0.5, "the lawn is open to the sky", "The lawn is covered")

    # The watch shows the time and the weather.
    weather.minutes = 13. * 60. + 5.
    weather.storm = 1.
    weather.thundery = true
    rig._watch(0.)
    check(rig.watch.dial.minutes == 785 and rig.watch.dial.weather == Weather.THUNDER_STORM,
        "the watch shows the time and the storm", "The watch shows the wrong time or weather")
    print("Weather checks completed with ", "failures" if failed else "0 failures")
    quit(1 if failed else 0)
