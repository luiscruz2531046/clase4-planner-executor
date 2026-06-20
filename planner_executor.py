import logging
import sys
from pathlib import Path
from typing import Any, Dict, List


Message = Dict[str, Any]
Step = Dict[str, Any]


def configure_logging(log_file: str = "run.log") -> logging.Logger:
    logger = logging.getLogger("PlannerExecutorClase4")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


class PlannerAgent:
    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def create_plan(self, goal: str) -> Message:
        if not goal.strip():
            raise ValueError("La meta no puede estar vacia.")

        steps: List[Step] = [
            {
                "id": 1,
                "task": "Analizar la meta general del usuario",
                "status": "pending",
                "simulate_fail": False,
            },
            {
                "id": 2,
                "task": "Dividir la actividad en pasos claros",
                "status": "pending",
                "simulate_fail": True,
            },
            {
                "id": 3,
                "task": "Ejecutar los pasos de manera simulada",
                "status": "pending",
                "simulate_fail": False,
            },
            {
                "id": 4,
                "task": "Validar resultados y registrar evidencias",
                "status": "pending",
                "simulate_fail": False,
            },
        ]

        message: Message = {
            "from": "PlannerAgent",
            "to": "ExecutorAgent",
            "type": "plan",
            "content": {
                "goal": goal,
                "steps": steps,
            },
        }

        self.logger.info("PlannerAgent creo un plan con %s pasos.", len(steps))
        self.logger.info("Mensaje enviado: %s", message)

        return message

    def replan_failed_step(self, failed_step: Step) -> Message:
        new_step: Step = {
            "id": failed_step["id"],
            "task": "Reintentar paso corregido: " + failed_step["task"],
            "status": "pending",
            "simulate_fail": False,
        }

        message: Message = {
            "from": "PlannerAgent",
            "to": "ExecutorAgent",
            "type": "replan",
            "content": {
                "reason": "Se detecto un paso fallido y se genero una version corregida.",
                "step": new_step,
            },
        }

        self.logger.info("PlannerAgent realizo replaneacion controlada.")
        self.logger.info("Mensaje enviado: %s", message)

        return message


class ExecutorAgent:
    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def execute_step(self, step: Step) -> Step:
        self.logger.info("ExecutorAgent recibe paso: %s", step)

        try:
            if step.get("simulate_fail", False):
                raise RuntimeError("Fallo simulado para demostrar replaneacion.")

            step["status"] = "done"
            step["result"] = "Paso ejecutado correctamente."

        except Exception as error:
            step["status"] = "failed"
            step["result"] = str(error)

        self.logger.info("Resultado del paso: %s", step)
        return step

    def execute_plan(self, message: Message) -> Message:
        results = []

        if message["type"] == "plan":
            steps = message["content"]["steps"]

            for step in steps:
                results.append(self.execute_step(step))

        elif message["type"] == "replan":
            step = message["content"]["step"]
            results.append(self.execute_step(step))

        response: Message = {
            "from": "ExecutorAgent",
            "to": "PlannerAgent",
            "type": "execution_result",
            "content": {
                "results": results,
            },
        }

        self.logger.info("ExecutorAgent responde con: %s", response)
        return response


class Orchestrator:
    def __init__(self, log_file: str = "run.log", max_replans: int = 1):
        self.logger = configure_logging(log_file)
        self.planner = PlannerAgent(self.logger)
        self.executor = ExecutorAgent(self.logger)
        self.max_replans = max_replans

    def run(self, goal: str) -> Dict[str, Any]:
        self.logger.info("Inicio del sistema Planner--Executor.")
        self.logger.info("Meta recibida: %s", goal)

        final_results = []
        replan_count = 0

        try:
            plan_message = self.planner.create_plan(goal)
            execution_message = self.executor.execute_plan(plan_message)

            for result in execution_message["content"]["results"]:
                final_results.append(result)

                if result["status"] == "failed" and replan_count < self.max_replans:
                    replan_count += 1
                    self.logger.info("Se detecto fallo. Inicia replaneacion controlada.")

                    replan_message = self.planner.replan_failed_step(result)
                    replan_result = self.executor.execute_plan(replan_message)

                    final_results.extend(replan_result["content"]["results"])

            has_failed = any(step["status"] == "failed" for step in final_results)
            has_replan = replan_count > 0

            if has_failed and has_replan:
                final_status = "done_after_replan"
            elif has_failed:
                final_status = "failed"
            else:
                final_status = "done"

            summary = {
                "goal": goal,
                "status": final_status,
                "replans": replan_count,
                "results": final_results,
            }

            self.logger.info("Resumen final: %s", summary)
            return summary

        except Exception as error:
            self.logger.exception("Error general del orquestador.")
            return {
                "goal": goal,
                "status": "failed",
                "error": str(error),
                "results": final_results,
            }


if __name__ == "__main__":
    goal = "Organizar la elaboracion de un reporte academico sobre sistemas multiagente y Planner-Executor."

    orchestrator = Orchestrator()
    summary = orchestrator.run(goal)

    print("\n===== RESUMEN FINAL =====")
    print("Meta:", summary["goal"])
    print("Estado final:", summary["status"])
    print("Replaneaciones:", summary["replans"])

    print("\nPasos ejecutados:")
    for step in summary["results"]:
        print(f"- Paso {step['id']}: {step['task']} -> {step['status']}")

    print("\nArchivo run.log generado correctamente.")
