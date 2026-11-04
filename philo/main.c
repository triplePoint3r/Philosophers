/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   main.c                                             :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:44 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/15 17:20:58 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "header.h"

static void	init_meal_times(t_table *t)
{
	int	i;

	t->start_time = get_time_ms();
	i = 0;
	while (i < t->n_philosophers)
	{
		t->philo[i].last_time_eat = t->start_time;
		i++;
	}
}

static void	join_threads(t_table *t, int created)
{
	int	i;

	i = 0;
	while (i < created)
	{
		pthread_join(t->philo[i].thread_philo, NULL);
		i++;
	}
}

int	start_sim(t_table *t)
{
	int	i;

	init_meal_times(t);
	i = 0;
	while (i < t->n_philosophers)
	{
		if (pthread_create(&t->philo[i].thread_philo, NULL,
				routine, &t->philo[i]) != 0)
		{
			set_simulation_end(t);
			join_threads(t, i);
			return (1);
		}
		i++;
	}
	monitor(t);
	join_threads(t, t->n_philosophers);
	return (0);
}

int	main(int argc, char **argv)
{
	t_table	*t;

	if (validate_input(argc, argv))
		return (1);
	t = init_program(argc, argv);
	if (t == NULL)
		return (1);
	start_sim(t);
	clean_table(t);
	return (0);
}
