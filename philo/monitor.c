/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   monitor.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:50 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/15 17:21:21 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "header.h"

static int	check_dead(t_philo *p)
{
	long	last_meal;

	pthread_mutex_lock(&p->meal_lock);
	last_meal = p->last_time_eat;
	pthread_mutex_unlock(&p->meal_lock);
	if (get_time_ms() - last_meal > p->table->time_to_die)
	{
		print_death(p);
		return (1);
	}
	return (0);
}

static int	check_eats(t_table *t)
{
	int	i;
	int	finished;

	if (t->num_of_meals == -1)
		return (0);
	i = 0;
	finished = 1;
	while (i < t->n_philosophers)
	{
		pthread_mutex_lock(&t->philo[i].meal_lock);
		if (t->philo[i].meals < t->num_of_meals)
			finished = 0;
		pthread_mutex_unlock(&t->philo[i].meal_lock);
		i++;
	}
	return (finished);
}

int	monitor(t_table *t)
{
	int	i;

	while (!get_simulation_end(t))
	{
		i = 0;
		while (i < t->n_philosophers && !get_simulation_end(t))
		{
			if (check_dead(&t->philo[i]))
				return (0);
			i++;
		}
		if (check_eats(t))
		{
			set_simulation_end(t);
			return (0);
		}
		usleep(250);
	}
	return (0);
}
