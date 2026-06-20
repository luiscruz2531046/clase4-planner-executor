from planner_executor import PlannerAgent, ExecutorAgent, Orchestrator, configure_logging


def test_planner_crea_entre_tres_y_cinco_pasos(tmp_path):
    logger = configure_logging(str(tmp_path / "test.log"))
    planner = PlannerAgent(logger)

    message = planner.create_plan("Elaborar reporte de Clase 4")

    steps = message["content"]["steps"]

    assert message["from"] == "PlannerAgent"
    assert message["to"] == "ExecutorAgent"
    assert message["type"] == "plan"
    assert 3 <= len(steps) <= 5


def test_executor_marca_paso_done(tmp_path):
    logger = configure_logging(str(tmp_path / "test.log"))
    executor = ExecutorAgent(logger)

    step = {
        "id": 1,
        "task": "Ejecutar paso de prueba",
        "status": "pending",
        "simulate_fail": False,
    }

    result = executor.execute_step(step)

    assert result["status"] == "done"
    assert result["result"] == "Paso ejecutado correctamente."


def test_executor_marca_paso_failed(tmp_path):
    logger = configure_logging(str(tmp_path / "test.log"))
    executor = ExecutorAgent(logger)

    step = {
        "id": 2,
        "task": "Paso con fallo simulado",
        "status": "pending",
        "simulate_fail": True,
    }

    result = executor.execute_step(step)

    assert result["status"] == "failed"
    assert "Fallo simulado" in result["result"]


def test_orchestrator_replanea_cuando_falla_un_paso(tmp_path):
    log_file = tmp_path / "run.log"
    orchestrator = Orchestrator(log_file=str(log_file), max_replans=1)

    summary = orchestrator.run("Organizar reporte sobre sistemas multiagente")

    assert summary["status"] == "done_after_replan"
    assert summary["replans"] == 1
    assert log_file.exists()

    statuses = [step["status"] for step in summary["results"]]

    assert "failed" in statuses
    assert "done" in statuses
